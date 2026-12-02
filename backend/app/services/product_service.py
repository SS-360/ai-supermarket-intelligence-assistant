"""Product catalog querying, search, filtering, and response serialization."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session, joinedload

from ..models import Category, Inventory, Offer, Product
from ..schemas import ActiveOfferSummary, ProductResponse
from .offer_service import (
    compute_discounted_price,
    get_active_offers_map,
    get_best_offer_for_product,
)


def serialize_product(
    product: Product,
    by_product: Dict[int, Offer],
    by_category: Dict[int, Offer],
) -> ProductResponse:
    base_price = float(product.price)
    offer = get_best_offer_for_product(product, by_product, by_category)
    discounted_price, badge = compute_discounted_price(base_price, offer)
    inv = product.inventory
    available = int(inv.available_quantity) if inv else 0
    reorder = int(inv.reorder_level) if inv else 15

    offer_summary = None
    if offer:
        offer_summary = ActiveOfferSummary(
            id=offer.id,
            title=offer.title,
            discount_type=offer.discount_type,
            discount_value=float(offer.discount_value),
            end_date=offer.end_date,
        )

    return ProductResponse(
        id=product.id,
        sku=product.sku,
        name=product.name,
        brand=product.brand,
        category_id=product.category_id,
        category_name=product.category.name if product.category else "Uncategorized",
        description=product.description,
        unit=product.unit,
        price=round(base_price, 2),
        discounted_price=discounted_price,
        discount_badge=badge,
        active_offer=offer_summary,
        aisle_location=product.aisle_location,
        image_url=product.image_url,
        is_featured=product.is_featured,
        is_active=product.is_active,
        popularity_score=product.popularity_score,
        available_quantity=available,
        reorder_level=reorder,
        in_stock=available > 0,
        is_low_stock=available < reorder,
        data_source=product.data_source,
        created_at=product.created_at,
    )


def search_products(
    db: Session,
    q: Optional[str] = None,
    category_id: Optional[int] = None,
    category_slug: Optional[str] = None,
    brand: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    featured_only: bool = False,
    in_stock_only: bool = False,
    on_offer_only: bool = False,
    include_inactive: bool = False,
    data_source: Optional[str] = None,
    sort_by: str = "popularity",
    page: int = 1,
    page_size: int = 24,
) -> Tuple[List[ProductResponse], int, List[str]]:
    by_product, by_category = get_active_offers_map(db)

    query = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .outerjoin(Inventory, Inventory.product_id == Product.id)
        .join(Category, Category.id == Product.category_id)
    )

    if not include_inactive:
        query = query.filter(Product.is_active == True)

    if data_source in ("demo", "real"):
        query = query.filter(Product.data_source == data_source)

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(term),
                Product.brand.ilike(term),
                Product.sku.ilike(term),
                Product.description.ilike(term),
                Category.name.ilike(term),
            )
        )

    if category_id is not None:
        query = query.filter(Product.category_id == category_id)
    if category_slug:
        query = query.filter(Category.slug == category_slug)
    if brand and brand.strip():
        query = query.filter(Product.brand.ilike(brand.strip()))
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    if featured_only:
        query = query.filter(Product.is_featured == True)
    if in_stock_only:
        query = query.filter(Inventory.available_quantity > 0)

    # Collect matching brands before pagination
    brands_rows = (
        query.with_entities(Product.brand)
        .distinct()
        .order_by(asc(Product.brand))
        .all()
    )
    brands = [b[0] for b in brands_rows if b[0]]

    if sort_by == "price_asc":
        query = query.order_by(asc(Product.price), asc(Product.name))
    elif sort_by == "price_desc":
        query = query.order_by(desc(Product.price), asc(Product.name))
    elif sort_by == "name":
        query = query.order_by(asc(Product.name))
    elif sort_by == "newest":
        query = query.order_by(desc(Product.created_at), desc(Product.id))
    else:
        query = query.order_by(desc(Product.popularity_score), asc(Product.name))

    all_products = query.all()
    serialized = [serialize_product(p, by_product, by_category) for p in all_products]

    if on_offer_only:
        serialized = [item for item in serialized if item.active_offer is not None]

    # When filtering max_price, include items whose discounted price fits budget too?
    # Note: price filter already checked base price; if needed keep consistent.
    total = len(serialized)
    start = (max(1, page) - 1) * page_size
    end = start + page_size
    return serialized[start:end], total, brands
