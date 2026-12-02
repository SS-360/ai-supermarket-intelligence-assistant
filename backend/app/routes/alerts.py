"""Admin alert monitoring and resolution routes."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from ..auth import require_admin
from ..database import get_db
from ..models import Alert, User
from ..schemas import AlertResponse
from ..services.alert_service import sync_all_alerts

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


def _serialize_alert(a: Alert) -> AlertResponse:
    return AlertResponse(
        id=a.id,
        product_id=a.product_id,
        product_name=a.product.name if a.product else f"Product #{a.product_id}",
        sku=a.product.sku if a.product else "",
        batch_id=a.batch_id,
        batch_number=a.batch.batch_number if a.batch else None,
        alert_type=a.alert_type,
        severity=a.severity,
        message=a.message,
        current_value=a.current_value,
        threshold_value=a.threshold_value,
        status=a.status,
        resolved_at=a.resolved_at,
        data_source=a.data_source,
        created_at=a.created_at,
    )


@router.get("", response_model=List[AlertResponse])
def list_alerts(
    status_filter: Optional[str] = Query(default="active", alias="status"),
    alert_type: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sync_stats = sync_all_alerts(db)
    if sync_stats["created"] > 0 or sync_stats["auto_resolved"] > 0:
        db.commit()

    q = db.query(Alert).options(joinedload(Alert.product), joinedload(Alert.batch))
    if status_filter in ("active", "resolved"):
        q = q.filter(Alert.status == status_filter)
    if alert_type in ("low_stock", "expiring_soon", "expired"):
        q = q.filter(Alert.alert_type == alert_type)
    rows = q.order_by(desc(Alert.created_at), desc(Alert.id)).all()
    return [_serialize_alert(r) for r in rows]


@router.post("/sync")
def trigger_alert_sync(
    warning_days: Optional[int] = Query(default=None, ge=1, le=90),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stats = sync_all_alerts(db, warning_days=warning_days)
    db.commit()
    return stats


@router.post("/{alert_id}/resolve", response_model=AlertResponse)
def resolve_alert(
    alert_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    alert = (
        db.query(Alert)
        .options(joinedload(Alert.product), joinedload(Alert.batch))
        .filter(Alert.id == alert_id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")

    alert.status = "resolved"
    alert.resolved_by = admin.id
    alert.resolved_at = datetime.now()
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)
