"""Sales transactions and store pickup reservation routes."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from ..auth import get_current_user, require_admin
from ..database import get_db
from ..models import CartItem, Sale, SaleItem, User
from ..schemas import SaleCreateRequest, SaleResponse
from ..services.sale_service import record_sale, serialize_sale

router = APIRouter(prefix="/api/sales", tags=["Sales"])


@router.get("", response_model=List[SaleResponse])
def list_sales(
    days: int = Query(default=30, ge=1, le=365),
    data_source: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cutoff = datetime.now() - timedelta(days=days)
    q = (
        db.query(Sale)
        .options(joinedload(Sale.items).joinedload(SaleItem.product))
        .filter(Sale.sale_date >= cutoff)
    )
    if data_source in ("demo", "real"):
        q = q.filter(Sale.data_source == data_source)
    sales = q.order_by(desc(Sale.sale_date), desc(Sale.id)).limit(limit).all()
    return [serialize_sale(s) for s in sales]


@router.get("/my", response_model=List[SaleResponse])
def list_my_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sales = (
        db.query(Sale)
        .options(joinedload(Sale.items).joinedload(SaleItem.product))
        .filter(Sale.customer_id == current_user.id)
        .order_by(desc(Sale.sale_date), desc(Sale.id))
        .limit(30)
        .all()
    )
    return [serialize_sale(s) for s in sales]


@router.post("", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
def create_sale(
    payload: SaleCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Customers can only confirm store pickup / pay-at-counter baskets for themselves as real transactions
    if current_user.role != "admin":
        payload.channel = "store_pickup"
        payload.payment_method = "Pay at Store Counter"
        payload.data_source = "real"
        customer_id = current_user.id
    else:
        customer_id = None

    try:
        sale = record_sale(
            db,
            payload=payload,
            customer_id=customer_id,
            performed_by=current_user.id,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    # Clear user's cart if customer confirmed pickup basket
    if current_user.role != "admin":
        db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()
        db.commit()

    return serialize_sale(sale)
