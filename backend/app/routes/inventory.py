"""Admin inventory management and stock movement history routes."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from ..auth import require_admin
from ..database import get_db
from ..models import Inventory, InventoryMovement, Product, User
from ..schemas import InventoryMovementResponse, InventoryUpdateRequest
from ..services.alert_service import sync_all_alerts
from ..services.audit_service import log_audit_event
from ..services.inventory_service import adjust_inventory_level, mark_expired_batches

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


@router.get("")
def list_inventory(
    low_stock_only: bool = Query(default=False),
    data_source: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if mark_expired_batches(db) > 0:
        db.commit()

    q = (
        db.query(Inventory)
        .options(joinedload(Inventory.product).joinedload(Product.category))
        .join(Product, Product.id == Inventory.product_id)
        .filter(Product.is_active == True)
    )
    if data_source in ("demo", "real"):
        q = q.filter(Product.data_source == data_source)
    if low_stock_only:
        q = q.filter(Inventory.available_quantity < Inventory.reorder_level)

    rows = q.order_by(Inventory.available_quantity.asc()).all()
    return [
        {
            "product_id": inv.product_id,
            "sku": inv.product.sku,
            "product_name": inv.product.name,
            "brand": inv.product.brand,
            "category_name": inv.product.category.name if inv.product.category else "",
            "available_quantity": inv.available_quantity,
            "reserved_quantity": inv.reserved_quantity,
            "reorder_level": inv.reorder_level,
            "max_stock_level": inv.max_stock_level,
            "is_low_stock": inv.available_quantity < inv.reorder_level,
            "last_restocked_at": inv.last_restocked_at.isoformat() if inv.last_restocked_at else None,
            "data_source": inv.product.data_source,
        }
        for inv in rows
    ]


@router.put("/{product_id}")
def update_inventory(
    product_id: int,
    payload: InventoryUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    try:
        inv = adjust_inventory_level(
            db,
            product=product,
            target_quantity=payload.available_quantity,
            delta=payload.adjustment_delta,
            reorder_level=payload.reorder_level,
            max_stock_level=payload.max_stock_level,
            expiry_date_for_addition=payload.expiry_date_for_addition,
            performed_by=admin.id,
            note=payload.reference_note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    sync_all_alerts(db, product_id=product.id)
    log_audit_event(
        db,
        action="INVENTORY_UPDATE",
        entity_type="inventory",
        entity_id=product.id,
        user_id=admin.id,
        details=f"Stock={inv.available_quantity}, Reorder={inv.reorder_level}",
    )
    db.commit()
    return {
        "product_id": product.id,
        "available_quantity": inv.available_quantity,
        "reorder_level": inv.reorder_level,
        "max_stock_level": inv.max_stock_level,
        "is_low_stock": inv.available_quantity < inv.reorder_level,
    }


@router.get("/movements", response_model=List[InventoryMovementResponse])
def list_movements(
    product_id: Optional[int] = Query(default=None, gt=0),
    limit: int = Query(default=60, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(InventoryMovement).order_by(desc(InventoryMovement.created_at), desc(InventoryMovement.id))
    if product_id is not None:
        q = q.filter(InventoryMovement.product_id == product_id)
    moves = q.limit(limit).all()

    prod_ids = {m.product_id for m in moves}
    user_ids = {m.performed_by for m in moves if m.performed_by}
    prods = {p.id: p for p in db.query(Product).filter(Product.id.in_(prod_ids)).all()} if prod_ids else {}
    users = {u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()} if user_ids else {}

    return [
        InventoryMovementResponse(
            id=m.id,
            product_id=m.product_id,
            product_name=prods[m.product_id].name if m.product_id in prods else None,
            sku=prods[m.product_id].sku if m.product_id in prods else None,
            batch_id=m.batch_id,
            movement_type=m.movement_type,
            quantity_change=m.quantity_change,
            quantity_after=m.quantity_after,
            reference_note=m.reference_note,
            performed_by_email=users[m.performed_by].email if m.performed_by in users else None,
            created_at=m.created_at,
        )
        for m in moves
    ]
