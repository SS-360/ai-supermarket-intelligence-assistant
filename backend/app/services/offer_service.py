"""Offer evaluation and automatic expiration management."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional, Tuple

from sqlalchemy.orm import Session

from ..models import Offer, Product


def deactivate_expired_offers(db: Session, now: Optional[datetime] = None) -> int:
    """Deactivate any offers whose end_date has passed."""
    current_time = now or datetime.now()
    expired = (
        db.query(Offer)
        .filter(Offer.is_active == True, Offer.end_date < current_time)
        .all()
    )
    for offer in expired:
        offer.is_active = False
    if expired:
        db.flush()
    return len(expired)


def compute_discounted_price(base_price: float, offer: Optional[Offer]) -> Tuple[float, Optional[str]]:
    """Return (discounted_price, badge_label) for a base price and optional offer."""
    if not offer:
        return round(base_price, 2), None

    val = float(offer.discount_value)
    if offer.discount_type == "percentage":
        discounted = max(0.0, base_price * (1.0 - val / 100.0))
        badge = f"{int(val) if val.is_integer() else val}% OFF"
    else:
        discounted = max(0.0, base_price - val)
        badge = f"Rs.{int(val) if val.is_integer() else val} OFF"
    return round(discounted, 2), badge


def get_active_offers_map(
    db: Session, now: Optional[datetime] = None
) -> Tuple[Dict[int, Offer], Dict[int, Offer]]:
    """
    Returns (product_offers_by_product_id, category_offers_by_category_id)
    for currently valid offers after auto-deactivating expired ones.
    """
    current_time = now or datetime.now()
    deactivate_expired_offers(db, current_time)

    active_offers = (
        db.query(Offer)
        .filter(
            Offer.is_active == True,
            Offer.start_date <= current_time,
            Offer.end_date >= current_time,
        )
        .all()
    )

    by_product: Dict[int, Offer] = {}
    by_category: Dict[int, Offer] = {}
    for offer in active_offers:
        if offer.product_id:
            existing = by_product.get(offer.product_id)
            if not existing or float(offer.discount_value) > float(existing.discount_value):
                by_product[offer.product_id] = offer
        elif offer.category_id:
            existing = by_category.get(offer.category_id)
            if not existing or float(offer.discount_value) > float(existing.discount_value):
                by_category[offer.category_id] = offer

    return by_product, by_category


def get_best_offer_for_product(
    product: Product,
    by_product: Dict[int, Offer],
    by_category: Dict[int, Offer],
) -> Optional[Offer]:
    prod_offer = by_product.get(product.id)
    cat_offer = by_category.get(product.category_id)
    if not prod_offer:
        return cat_offer
    if not cat_offer:
        return prod_offer
    base_price = float(product.price)
    p_price, _ = compute_discounted_price(base_price, prod_offer)
    c_price, _ = compute_discounted_price(base_price, cat_offer)
    return prod_offer if p_price <= c_price else cat_offer
