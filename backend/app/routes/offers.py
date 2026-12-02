"""Promotional offers and automatic expiration management routes."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from ..auth import require_admin
from ..database import get_db
from ..models import Category, Offer, Product, User
from ..schemas import OfferCreateRequest, OfferResponse, OfferUpdateRequest
from ..services.offer_service import deactivate_expired_offers

router = APIRouter(prefix="/api/offers", tags=["Offers"])


def _serialize_offer(o: Offer, now: datetime) -> OfferResponse:
    valid = bool(o.is_active and o.start_date <= now <= o.end_date)
    return OfferResponse(
        id=o.id,
        title=o.title,
        description=o.description,
        product_id=o.product_id,
        product_name=o.product.name if o.product else None,
        category_id=o.category_id,
        category_name=o.category.name if o.category else None,
        discount_type=o.discount_type,
        discount_value=float(o.discount_value),
        min_quantity=o.min_quantity,
        start_date=o.start_date,
        end_date=o.end_date,
        is_active=o.is_active,
        is_currently_valid=valid,
        data_source=o.data_source,
    )


@router.get("", response_model=List[OfferResponse])
def list_offers(
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    if deactivate_expired_offers(db, now) > 0:
        db.commit()

    q = db.query(Offer).options(joinedload(Offer.product), joinedload(Offer.category))
    if not include_inactive:
        q = q.filter(Offer.is_active == True, Offer.start_date <= now, Offer.end_date >= now)
    offers = q.order_by(Offer.end_date.asc()).all()
    return [_serialize_offer(o, now) for o in offers]


@router.post("", response_model=OfferResponse, status_code=status.HTTP_201_CREATED)
def create_offer(
    payload: OfferCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.end_date <= payload.start_date:
        raise HTTPException(status_code=400, detail="Offer end_date must be after start_date.")
    if payload.discount_type == "percentage" and payload.discount_value > 95:
        raise HTTPException(status_code=400, detail="Percentage discount cannot exceed 95%.")
    if payload.product_id and not db.query(Product).filter(Product.id == payload.product_id).first():
        raise HTTPException(status_code=404, detail="Target product not found.")
    if payload.category_id and not db.query(Category).filter(Category.id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Target category not found.")

    offer = Offer(
        title=payload.title.strip(),
        description=payload.description,
        product_id=payload.product_id,
        category_id=payload.category_id,
        discount_type=payload.discount_type,
        discount_value=Decimal(f"{payload.discount_value:.2f}"),
        min_quantity=payload.min_quantity,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_active=payload.is_active and payload.end_date >= datetime.now(),
        data_source=payload.data_source,
    )
    db.add(offer)
    db.commit()
    offer = db.query(Offer).options(joinedload(Offer.product), joinedload(Offer.category)).filter(Offer.id == offer.id).first()
    return _serialize_offer(offer, datetime.now())


@router.put("/{offer_id}", response_model=OfferResponse)
def update_offer(
    offer_id: int,
    payload: OfferUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    offer = db.query(Offer).options(joinedload(Offer.product), joinedload(Offer.category)).filter(Offer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found.")

    if payload.title is not None:
        offer.title = payload.title.strip()
    if payload.description is not None:
        offer.description = payload.description
    if payload.discount_type is not None:
        offer.discount_type = payload.discount_type
    if payload.discount_value is not None:
        offer.discount_value = Decimal(f"{payload.discount_value:.2f}")
    if payload.start_date is not None:
        offer.start_date = payload.start_date
    if payload.end_date is not None:
        offer.end_date = payload.end_date
    if payload.is_active is not None:
        offer.is_active = payload.is_active

    if offer.end_date < datetime.now():
        offer.is_active = False

    db.commit()
    db.refresh(offer)
    return _serialize_offer(offer, datetime.now())


@router.delete("/{offer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_offer(
    offer_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found.")
    db.delete(offer)
    db.commit()
