"""Automatic alert generation and deduplication for low stock and batch expiry."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Dict, Optional

from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Alert, Inventory, Product, ProductBatch
from .inventory_service import mark_expired_batches, recalculate_product_inventory


def _ensure_active_alert(
    db: Session,
    product_id: int,
    alert_type: str,
    severity: str,
    message: str,
    data_source: str,
    batch_id: Optional[int] = None,
    current_value: Optional[int] = None,
    threshold_value: Optional[int] = None,
) -> bool:
    """Create an active alert only if one does not already exist for this key."""
    query = db.query(Alert).filter(
        Alert.product_id == product_id,
        Alert.alert_type == alert_type,
        Alert.status == "active",
    )
    if batch_id is None:
        query = query.filter(Alert.batch_id.is_(None))
    else:
        query = query.filter(Alert.batch_id == batch_id)

    existing = query.first()
    if existing:
        if (
            existing.severity != severity
            or existing.message != message
            or existing.current_value != current_value
            or existing.threshold_value != threshold_value
        ):
            existing.severity = severity
            existing.message = message
            existing.current_value = current_value
            existing.threshold_value = threshold_value
        return False

    alert = Alert(
        product_id=product_id,
        batch_id=batch_id,
        alert_type=alert_type,
        severity=severity,
        message=message,
        current_value=current_value,
        threshold_value=threshold_value,
        status="active",
        data_source=data_source,
    )
    db.add(alert)
    return True


def sync_all_alerts(
    db: Session,
    warning_days: Optional[int] = None,
    product_id: Optional[int] = None,
) -> Dict[str, int]:
    """
    Evaluate low-stock, expiring-soon, and expired batches across products.
    Avoids duplicate active alerts and auto-resolves low-stock alerts when replenished.
    """
    settings = get_settings()
    warn_days = warning_days if warning_days is not None else settings.EXPIRY_WARNING_DAYS
    today = date.today()
    warn_cutoff = today + timedelta(days=warn_days)

    mark_expired_batches(db, today=today)

    prod_query = db.query(Product).filter(Product.is_active == True)
    if product_id is not None:
        prod_query = prod_query.filter(Product.id == product_id)
    products = prod_query.all()

    created_count = 0
    resolved_count = 0

    for prod in products:
        available_qty = recalculate_product_inventory(db, prod.id, ref_date=today)
        inv = db.query(Inventory).filter(Inventory.product_id == prod.id).first()
        reorder = inv.reorder_level if inv else settings.DEFAULT_REORDER_LEVEL

        # 1. Low Stock Alert check
        if available_qty < reorder:
            severity = "critical" if available_qty == 0 else "warning"
            msg = (
                f"{prod.name} ({prod.sku}) is out of non-expired stock (0 vs reorder level {reorder})."
                if available_qty == 0
                else f"Low stock: {prod.name} ({prod.sku}) has {available_qty} units left (reorder level: {reorder})."
            )
            if _ensure_active_alert(
                db,
                product_id=prod.id,
                batch_id=None,
                alert_type="low_stock",
                severity=severity,
                message=msg,
                current_value=available_qty,
                threshold_value=reorder,
                data_source=prod.data_source,
            ):
                created_count += 1
        else:
            active_low = (
                db.query(Alert)
                .filter(
                    Alert.product_id == prod.id,
                    Alert.alert_type == "low_stock",
                    Alert.status == "active",
                )
                .all()
            )
            for a in active_low:
                a.status = "resolved"
                a.resolved_at = datetime.now()
                resolved_count += 1

        # 2. Batch Expiry & Expiring-Soon Checks
        batches = (
            db.query(ProductBatch)
            .filter(ProductBatch.product_id == prod.id, ProductBatch.quantity > 0)
            .all()
        )
        for batch in batches:
            days_left = (batch.expiry_date - today).days
            if batch.is_expired or days_left < 0:
                msg = (
                    f"Expired batch {batch.batch_number} of {prod.name} ({batch.quantity} units) "
                    f"expired on {batch.expiry_date.isoformat()} and was excluded from sellable stock."
                )
                if _ensure_active_alert(
                    db,
                    product_id=prod.id,
                    batch_id=batch.id,
                    alert_type="expired",
                    severity="critical",
                    message=msg,
                    current_value=days_left,
                    threshold_value=0,
                    data_source=prod.data_source,
                ):
                    created_count += 1
                # Resolve any older expiring_soon alert for the same now-expired batch
                older_soon = (
                    db.query(Alert)
                    .filter(
                        Alert.product_id == prod.id,
                        Alert.batch_id == batch.id,
                        Alert.alert_type == "expiring_soon",
                        Alert.status == "active",
                    )
                    .all()
                )
                for a in older_soon:
                    a.status = "resolved"
                    a.resolved_at = datetime.now()
                    resolved_count += 1
            elif batch.expiry_date <= warn_cutoff:
                severity = "critical" if days_left <= 3 else "warning"
                msg = (
                    f"Batch {batch.batch_number} of {prod.name} ({batch.quantity} units) "
                    f"expires in {days_left} day(s) on {batch.expiry_date.isoformat()}."
                )
                if _ensure_active_alert(
                    db,
                    product_id=prod.id,
                    batch_id=batch.id,
                    alert_type="expiring_soon",
                    severity=severity,
                    message=msg,
                    current_value=days_left,
                    threshold_value=warn_days,
                    data_source=prod.data_source,
                ):
                    created_count += 1

    db.flush()
    return {"created": created_count, "auto_resolved": resolved_count}
