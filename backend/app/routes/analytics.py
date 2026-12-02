"""Admin dashboard overview and sales analytics routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..models import User
from ..services.analytics_service import get_dashboard_overview, get_sales_analytics

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
def dashboard_overview(
    data_source: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return get_dashboard_overview(db, data_source=data_source)


@router.get("/sales")
def sales_analytics(
    granularity: str = Query(default="daily", pattern="^(daily|weekly|monthly)$"),
    days: int = Query(default=30, ge=1, le=365),
    data_source: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return get_sales_analytics(
        db, granularity=granularity, days=days, data_source=data_source
    )
