"""Customer shopping cart routes (persistent basket without fake payment processing)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from ..auth import get_current_user
from ..database import get_db
from ..models import CartItem, Product, User
from ..schemas import CartAddRequest, CartItemResponse, CartResponse, CartUpdateRequest
from ..services.inventory_service import mark_expired_batches
from ..services.offer_service import (
    compute_discounted_price,
    get_active_offers_map,
    get_best_offer_for_product,
)

router = APIRouter(prefix="/api/cart", tags=["Shopping Cart"])


def _build_cart_response(db: Session, user_id: int) -> CartResponse:
    mark_expired_batches(db)
    by_product, by_category = get_active_offers_map(db)
    rows = (
        db.query(CartItem)
        .options(joinedload(CartItem.product).joinedload(Product.inventory))
        .filter(CartItem.user_id == user_id)
        .all()
    )

    items = []
    total_items = 0
    subtotal = 0.0
    total_discount = 0.0

    for ci in rows:
        p = ci.product
        if not p or not p.is_active:
            continue
        avail = int(p.inventory.available_quantity) if p.inventory else 0
        unit_price = float(p.price)
        offer = get_best_offer_for_product(p, by_product, by_category)
        disc_unit, _ = compute_discounted_price(unit_price, offer)
        line_sub = round(unit_price * ci.quantity, 2)
        line_tot = round(disc_unit * ci.quantity, 2)
        line_disc = round(line_sub - line_tot, 2)

        items.append(
            CartItemResponse(
                id=ci.id,
                product_id=p.id,
                sku=p.sku,
                name=p.name,
                brand=p.brand,
                unit=p.unit,
                image_url=p.image_url,
                aisle_location=p.aisle_location,
                quantity=ci.quantity,
                available_quantity=avail,
                unit_price=round(unit_price, 2),
                discounted_unit_price=disc_unit,
                line_subtotal=line_sub,
                line_discount=line_disc,
                line_total=line_tot,
            )
        )
        total_items += ci.quantity
        subtotal += line_sub
        total_discount += line_disc

    grand_total = round(subtotal - total_discount, 2)
    return CartResponse(
        items=items,
        total_items=total_items,
        subtotal=round(subtotal, 2),
        total_discount=round(total_discount, 2),
        grand_total=grand_total,
    )


@router.get("", response_model=CartResponse)
def get_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _build_cart_response(db, current_user.id)


@router.post("", response_model=CartResponse, status_code=status.HTTP_201_CREATED)
def add_to_cart(
    payload: CartAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mark_expired_batches(db)
    product = (
        db.query(Product)
        .options(joinedload(Product.inventory))
        .filter(Product.id == payload.product_id, Product.is_active == True)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    avail = int(product.inventory.available_quantity) if product.inventory else 0
    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.product_id == product.id)
        .first()
    )
    desired_qty = (existing.quantity if existing else 0) + payload.quantity
    if avail < desired_qty:
        raise HTTPException(
            status_code=400,
            detail=f"Only {avail} non-expired unit(s) of {product.name} are currently available.",
        )

    if existing:
        existing.quantity = desired_qty
    else:
        db.add(CartItem(user_id=current_user.id, product_id=product.id, quantity=desired_qty))
    db.commit()
    return _build_cart_response(db, current_user.id)


@router.put("/{product_id}", response_model=CartResponse)
def update_cart_item(
    product_id: int,
    payload: CartUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.product_id == product_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Item not in cart.")

    if payload.quantity <= 0:
        db.delete(item)
    else:
        product = db.query(Product).options(joinedload(Product.inventory)).filter(Product.id == product_id).first()
        avail = int(product.inventory.available_quantity) if product and product.inventory else 0
        if avail < payload.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Only {avail} non-expired unit(s) available.",
            )
        item.quantity = payload.quantity

    db.commit()
    return _build_cart_response(db, current_user.id)


@router.delete("/{product_id}", response_model=CartResponse)
def remove_from_cart(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.product_id == product_id)
        .first()
    )
    if item:
        db.delete(item)
        db.commit()
    return _build_cart_response(db, current_user.id)


@router.delete("", response_model=CartResponse)
def clear_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()
    db.commit()
    return _build_cart_response(db, current_user.id)
