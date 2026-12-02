"""Product batch and expiry management routes."""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from ..auth import require_admin
from ..config import get_settings
from ..database import get_db
from ..models import InventoryMovement, Product, ProductBatch, User
from ..schemas import BatchCreateRequest, BatchResponse, BatchUpdateRequest
from ..services.alert_service import sync_all_alerts
from ..services.inventory_service import (
    add_product_batch,
    mark_expired_batches,
    recalculate_product_inventory,
)

router = APIRouter(prefix="/api/batches", tags=["Batches & Expiry"])
settings = get_settings()


def _serialize_batch(b: ProductBatch, warn_days: int) -> BatchResponse:
    today = date.today()
    days_left = (b.expiry_date - today).days
    if b.is_expired or days_left < 0:
        status_label = "expired"
    elif days_left <= warn_days:
        status_label = "expiring_soon"
    else:
        status_label = "healthy"
    return BatchResponse(
        id=b.id,
        product_id=b.product_id,
        product_name=b.product.name if b.product else None,
        sku=b.product.sku if b.product else None,
        batch_number=b.batch_number,
        quantity=b.quantity,
        initial_quantity=b.initial_quantity,
        cost_price=float(b.cost_price) if b.cost_price is not None else None,
        manufactured_date=b.manufactured_date,
        expiry_date=b.expiry_date,
        is_expired=b.is_expired or days_left < 0,
        days_to_expiry=days_left,
        expiry_status=status_label,
        data_source=b.data_source,
        created_at=b.created_at,
    )


@router.get("", response_model=List[BatchResponse])
def list_batches(
    product_id: Optional[int] = Query(default=None, gt=0),
    expiry_status: Optional[str] = Query(default=None),
    warning_days: int = Query(default=settings.EXPIRY_WARNING_DAYS, ge=1, le=90),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if mark_expired_batches(db) > 0:
        db.commit()

    q = db.query(ProductBatch).options(joinedload(ProductBatch.product)).filter(ProductBatch.quantity > 0)
    if product_id is not None:
        q = q.filter(ProductBatch.product_id == product_id)

    batches = q.order_by(ProductBatch.expiry_date.asc()).all()
    serialized = [_serialize_batch(b, warning_days) for b in batches]
    if expiry_status in ("expired", "expiring_soon", "healthy"):
        serialized = [s for s in serialized if s.expiry_status == expiry_status]
    return serialized


@router.post("", response_model=BatchResponse, status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: BatchCreateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    batch = add_product_batch(
        db,
        product=product,
        batch_number=payload.batch_number.strip(),
        quantity=payload.quantity,
        expiry_date=payload.expiry_date,
        cost_price=payload.cost_price,
        manufactured_date=payload.manufactured_date,
        performed_by=admin.id,
        movement_type="restock",
        data_source=payload.data_source,
    )
    sync_all_alerts(db, product_id=product.id)
    db.commit()
    batch = db.query(ProductBatch).options(joinedload(ProductBatch.product)).filter(ProductBatch.id == batch.id).first()
    return _serialize_batch(batch, settings.EXPIRY_WARNING_DAYS)


@router.put("/{batch_id}", response_model=BatchResponse)
def update_batch(
    batch_id: int,
    payload: BatchUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    batch = db.query(ProductBatch).options(joinedload(ProductBatch.product)).filter(ProductBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")

    if payload.quantity is not None:
        batch.quantity = payload.quantity
    if payload.expiry_date is not None:
        batch.expiry_date = payload.expiry_date
        batch.is_expired = payload.expiry_date < date.today()
    if payload.is_expired is not None:
        batch.is_expired = payload.is_expired

    recalculate_product_inventory(db, batch.product_id)
    sync_all_alerts(db, product_id=batch.product_id)
    db.commit()
    db.refresh(batch)
    return _serialize_batch(batch, settings.EXPIRY_WARNING_DAYS)


@router.post("/{batch_id}/writeoff")
def writeoff_expired_batch(
    batch_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    batch = db.query(ProductBatch).filter(ProductBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")

    removed = batch.quantity
    batch.quantity = 0
    batch.is_expired = True
    avail = recalculate_product_inventory(db, batch.product_id)
    db.add(
        InventoryMovement(
            product_id=batch.product_id,
            batch_id=batch.id,
            movement_type="expired_writeoff",
            quantity_change=-removed,
            quantity_after=avail,
            reference_note=f"Written off expired batch {batch.batch_number}",
            performed_by=admin.id,
        )
    )
    sync_all_alerts(db, product_id=batch.product_id)
    db.commit()
    return {"message": f"Batch {batch.batch_number} ({removed} units) written off.", "available_quantity": avail}
