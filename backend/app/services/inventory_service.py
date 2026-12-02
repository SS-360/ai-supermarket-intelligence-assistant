"""Inventory, batch expiry enforcement, and FEFO stock deduction services."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from ..models import Inventory, InventoryMovement, Product, ProductBatch


def mark_expired_batches(db: Session, today: Optional[date] = None) -> int:
    """Flag batches whose expiry_date < today as expired."""
    ref_date = today or date.today()
    newly_expired = (
        db.query(ProductBatch)
        .filter(ProductBatch.expiry_date < ref_date, ProductBatch.is_expired == False)
        .all()
    )
    affected_products = set()
    for batch in newly_expired:
        batch.is_expired = True
        affected_products.add(batch.product_id)
    if newly_expired:
        db.flush()
        for pid in affected_products:
            recalculate_product_inventory(db, pid, ref_date=ref_date)
    return len(newly_expired)


def recalculate_product_inventory(
    db: Session, product_id: int, ref_date: Optional[date] = None
) -> int:
    """
    Recompute available_quantity strictly from non-expired batches with quantity > 0.
    Expired batches are ALWAYS excluded from available stock.
    """
    today = ref_date or date.today()
    valid_batches = (
        db.query(ProductBatch)
        .filter(
            ProductBatch.product_id == product_id,
            ProductBatch.is_expired == False,
            ProductBatch.expiry_date >= today,
            ProductBatch.quantity > 0,
        )
        .all()
    )
    total_valid = sum(int(b.quantity) for b in valid_batches)

    inv = db.query(Inventory).filter(Inventory.product_id == product_id).first()
    if not inv:
        inv = Inventory(product_id=product_id, available_quantity=total_valid)
        db.add(inv)
    else:
        inv.available_quantity = total_valid
    db.flush()
    return total_valid


def add_product_batch(
    db: Session,
    product: Product,
    batch_number: str,
    quantity: int,
    expiry_date: date,
    cost_price: Optional[float] = None,
    manufactured_date: Optional[date] = None,
    performed_by: Optional[int] = None,
    movement_type: str = "restock",
    note: Optional[str] = None,
    data_source: Optional[str] = None,
) -> ProductBatch:
    today = date.today()
    is_exp = expiry_date < today
    existing = (
        db.query(ProductBatch)
        .filter(
            ProductBatch.product_id == product.id,
            ProductBatch.batch_number == batch_number,
        )
        .first()
    )
    if existing:
        existing.quantity += quantity
        existing.initial_quantity += quantity
        existing.expiry_date = expiry_date
        existing.is_expired = is_exp
        batch = existing
    else:
        batch = ProductBatch(
            product_id=product.id,
            batch_number=batch_number,
            quantity=quantity,
            initial_quantity=quantity,
            cost_price=Decimal(str(cost_price)) if cost_price is not None else None,
            manufactured_date=manufactured_date,
            expiry_date=expiry_date,
            is_expired=is_exp,
            data_source=data_source or product.data_source,
        )
        db.add(batch)
        db.flush()

    new_qty = recalculate_product_inventory(db, product.id, ref_date=today)
    inv = db.query(Inventory).filter(Inventory.product_id == product.id).first()
    if inv and not is_exp:
        inv.last_restocked_at = datetime.now()

    db.add(
        InventoryMovement(
            product_id=product.id,
            batch_id=batch.id,
            movement_type=movement_type,
            quantity_change=quantity if not is_exp else 0,
            quantity_after=new_qty,
            reference_note=note or f"Batch {batch_number} added (exp: {expiry_date.isoformat()})",
            performed_by=performed_by,
        )
    )
    db.flush()
    return batch


def deduct_stock_fefo(
    db: Session,
    product_id: int,
    quantity_needed: int,
    performed_by: Optional[int] = None,
    movement_type: str = "sale",
    note: Optional[str] = None,
) -> List[Tuple[Optional[int], int]]:
    """
    Deduct stock using First-Expired-First-Out (FEFO) across valid non-expired batches.
    Raises ValueError if insufficient non-expired stock exists.
    Returns list of (batch_id, deducted_qty).
    """
    today = date.today()
    mark_expired_batches(db, today=today)

    valid_batches = (
        db.query(ProductBatch)
        .filter(
            ProductBatch.product_id == product_id,
            ProductBatch.is_expired == False,
            ProductBatch.expiry_date >= today,
            ProductBatch.quantity > 0,
        )
        .order_by(ProductBatch.expiry_date.asc(), ProductBatch.id.asc())
        .all()
    )
    total_available = sum(b.quantity for b in valid_batches)
    if total_available < quantity_needed:
        raise ValueError(
            f"Insufficient non-expired stock for product ID {product_id}: "
            f"requested {quantity_needed}, available {total_available}."
        )

    remaining = quantity_needed
    deductions: List[Tuple[Optional[int], int]] = []
    for batch in valid_batches:
        if remaining <= 0:
            break
        take = min(batch.quantity, remaining)
        batch.quantity -= take
        remaining -= take
        deductions.append((batch.id, take))

    new_qty = recalculate_product_inventory(db, product_id, ref_date=today)
    first_batch_id = deductions[0][0] if deductions else None
    db.add(
        InventoryMovement(
            product_id=product_id,
            batch_id=first_batch_id,
            movement_type=movement_type,
            quantity_change=-quantity_needed,
            quantity_after=new_qty,
            reference_note=note or f"{movement_type} deduction ({quantity_needed} units)",
            performed_by=performed_by,
        )
    )
    db.flush()
    return deductions


def adjust_inventory_level(
    db: Session,
    product: Product,
    target_quantity: Optional[int] = None,
    delta: Optional[int] = None,
    reorder_level: Optional[int] = None,
    max_stock_level: Optional[int] = None,
    expiry_date_for_addition: Optional[date] = None,
    performed_by: Optional[int] = None,
    note: Optional[str] = None,
) -> Inventory:
    """Safely update inventory target or delta while maintaining batch consistency."""
    today = date.today()
    mark_expired_batches(db, today=today)
    inv = db.query(Inventory).filter(Inventory.product_id == product.id).first()
    if not inv:
        inv = Inventory(product_id=product.id, available_quantity=0)
        db.add(inv)
        db.flush()

    if reorder_level is not None:
        inv.reorder_level = reorder_level
    if max_stock_level is not None:
        inv.max_stock_level = max_stock_level

    current_qty = recalculate_product_inventory(db, product.id, ref_date=today)
    change = 0
    if target_quantity is not None:
        change = target_quantity - current_qty
    elif delta is not None:
        change = delta

    if change > 0:
        exp_dt = expiry_date_for_addition or (today + timedelta(days=180))
        batch_num = f"ADJ-{product.sku}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        add_product_batch(
            db,
            product=product,
            batch_number=batch_num,
            quantity=change,
            expiry_date=exp_dt,
            performed_by=performed_by,
            movement_type="adjustment",
            note=note or f"Manual stock increase (+{change})",
        )
    elif change < 0:
        deduct_stock_fefo(
            db,
            product_id=product.id,
            quantity_needed=abs(change),
            performed_by=performed_by,
            movement_type="adjustment",
            note=note or f"Manual stock reduction ({change})",
        )

    db.refresh(inv)
    return inv
