"""Strictly parameterized SQLAlchemy retrieval templates for AI Chatbot."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, or_
from sqlalchemy.orm import Session, joinedload

from backend.app.models import Category, Inventory, Product, Recommendation
from backend.app.services.offer_service import (
    compute_discounted_price,
    get_active_offers_map,
    get_best_offer_for_product,
)

from .intent_classifier import ParsedIntent


def _to_product_card(
    p: Product,
    by_product: Dict[int, Any],
    by_category: Dict[int, Any],
) -> Dict[str, Any]:
    offer = get_best_offer_for_product(p, by_product, by_category)
    base_price = float(p.price)
    disc_price, _ = compute_discounted_price(base_price, offer)
    avail = int(p.inventory.available_quantity) if p.inventory else 0
    return {
        "id": p.id,
        "sku": p.sku,
        "name": p.name,
        "brand": p.brand,
        "category": p.category.name if p.category else "General",
        "unit": p.unit,
        "price": round(base_price, 2),
        "discounted_price": disc_price,
        "available_quantity": avail,
        "in_stock": avail > 0,
        "aisle_location": p.aisle_location,
        "offer_title": offer.title if offer else None,
        "image_url": p.image_url,
        "data_source": p.data_source,
    }


def retrieve_from_database(
    db: Session,
    parsed: ParsedIntent,
    data_scope: str = "all",
    context_product_ids: Optional[List[int]] = None,
    limit: int = 8,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Execute validated, parameterized ORM queries based on parsed intent.
    Returns (matched_products, recommended_products).
    """
    by_product, by_category = get_active_offers_map(db)

    base_q = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .join(Category, Category.id == Product.category_id)
        .outerjoin(Inventory, Inventory.product_id == Product.id)
        .filter(Product.is_active == True)
    )
    if data_scope in ("demo", "real"):
        base_q = base_q.filter(Product.data_source == data_scope)

    products: List[Product] = []
    recommendations: List[Dict[str, Any]] = []

    # Follow-up using prior session context product IDs
    if parsed.is_followup and context_product_ids:
        products = base_q.filter(Product.id.in_(context_product_ids)).limit(limit).all()

    elif parsed.intent == "offers_query":
        all_prods = base_q.order_by(desc(Product.popularity_score)).all()
        matched = []
        for p in all_prods:
            offer = get_best_offer_for_product(p, by_product, by_category)
            if offer is None:
                continue
            if parsed.search_terms:
                hay = f"{p.name} {p.brand} {p.category.name}".lower()
                if not any(t in hay for t in parsed.search_terms):
                    continue
            if parsed.max_price is not None and float(p.price) > parsed.max_price:
                continue
            matched.append(p)
        products = matched[:limit]

    elif parsed.intent == "category_query" and parsed.category_hint:
        q = base_q.filter(Category.name == parsed.category_hint)
        if parsed.max_price is not None:
            q = q.filter(Product.price <= parsed.max_price)
        if parsed.min_price is not None:
            q = q.filter(Product.price >= parsed.min_price)
        products = q.order_by(desc(Inventory.available_quantity), desc(Product.popularity_score)).limit(limit).all()

    elif parsed.intent == "budget_filter":
        q = base_q
        if parsed.max_price is not None:
            q = q.filter(Product.price <= parsed.max_price)
        if parsed.min_price is not None:
            q = q.filter(Product.price >= parsed.min_price)
        if parsed.category_hint:
            q = q.filter(Category.name == parsed.category_hint)
        elif parsed.search_terms:
            term_filters = [
                or_(
                    Product.name.ilike(f"%{t}%"),
                    Product.brand.ilike(f"%{t}%"),
                    Category.name.ilike(f"%{t}%"),
                )
                for t in parsed.search_terms
            ]
            q = q.filter(and_(*term_filters))
        products = q.filter(Inventory.available_quantity > 0).order_by(Product.price.asc()).limit(limit).all()

    elif parsed.search_terms:
        # First try matching ALL terms across name/brand/category
        all_term_filters = [
            or_(
                Product.name.ilike(f"%{t}%"),
                Product.brand.ilike(f"%{t}%"),
                Product.sku.ilike(f"%{t}%"),
                Category.name.ilike(f"%{t}%"),
            )
            for t in parsed.search_terms
        ]
        products = (
            base_q.filter(and_(*all_term_filters))
            .order_by(desc(Product.popularity_score))
            .limit(limit)
            .all()
        )
        # If 3+ terms had no exact AND match, require at least 2 matching terms (prevents 1-word hits on unknown brands like "Unicorn Milk")
        if not products and len(parsed.search_terms) >= 3:
            candidates = (
                base_q.filter(
                    or_(
                        *[
                            or_(Product.name.ilike(f"%{t}%"), Product.brand.ilike(f"%{t}%"))
                            for t in parsed.search_terms
                        ]
                    )
                )
                .all()
            )
            scored = []
            for p in candidates:
                hay = f"{p.name} {p.brand}".lower()
                hits = sum(1 for t in parsed.search_terms if t in hay)
                if hits >= 2:
                    scored.append((hits, p.popularity_score, p))
            scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
            products = [x[2] for x in scored[:limit]]

    elif parsed.category_hint:
        products = (
            base_q.filter(Category.name == parsed.category_hint)
            .order_by(desc(Product.popularity_score))
            .limit(limit)
            .all()
        )

    matched_cards = [_to_product_card(p, by_product, by_category) for p in products]

    # Fetch Apriori recommendations if recommendation intent OR a primary product was found
    if products and parsed.intent in ("recommendation_query", "product_search", "price_query", "stock_query"):
        seed_ids = [p.id for p in products[:3]]
        rec_rows = (
            db.query(Recommendation)
            .options(
                joinedload(Recommendation.recommended_product).joinedload(Product.category),
                joinedload(Recommendation.recommended_product).joinedload(Product.inventory),
            )
            .filter(Recommendation.product_id.in_(seed_ids))
            .order_by(desc(Recommendation.lift), desc(Recommendation.confidence))
            .limit(5)
            .all()
        )
        seen_rec_ids = set(seed_ids)
        for rec in rec_rows:
            rp = rec.recommended_product
            if rp and rp.is_active and rp.id not in seen_rec_ids:
                if data_scope in ("demo", "real") and rp.data_source != data_scope:
                    continue
                seen_rec_ids.add(rp.id)
                card = _to_product_card(rp, by_product, by_category)
                card["support"] = float(rec.support)
                card["confidence"] = float(rec.confidence)
                card["lift"] = float(rec.lift)
                recommendations.append(card)

    return matched_cards, recommendations
