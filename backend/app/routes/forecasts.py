"""Admin Demand Forecasting routes backed by XGBoost & Ridge baseline."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml_engine.forecasting.predict import generate_and_save_forecast

from ..auth import require_admin
from ..database import get_db
from ..models import Forecast, Inventory, Product, User
from ..schemas import ForecastTrainRequest

router = APIRouter(prefix="/api/forecasts", tags=["Demand Forecasting"])


@router.get("")
def list_forecast_summaries(
    data_source: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Forecast)
        .options(joinedload(Forecast.product).joinedload(Product.inventory))
        .order_by(desc(Forecast.generated_at))
    )
    if data_source in ("demo", "real"):
        q = q.filter(Forecast.data_source == data_source)

    rows = q.all()
    grouped = {}
    for f in rows:
        pid = f.product_id
        if pid not in grouped:
            avail = int(f.product.inventory.available_quantity) if f.product and f.product.inventory else 0
            grouped[pid] = {
                "product_id": pid,
                "sku": f.product.sku if f.product else "",
                "product_name": f.product.name if f.product else f"Product #{pid}",
                "available_quantity": avail,
                "model_name": f.model_name,
                "rmse": float(f.rmse) if f.rmse is not None else None,
                "mae": float(f.mae) if f.mae is not None else None,
                "mape": float(f.mape) if f.mape is not None else None,
                "is_experimental": f.is_experimental,
                "predicted_total_next_horizon": 0.0,
                "horizon_days": 0,
                "generated_at": f.generated_at.isoformat(),
                "data_source": f.data_source,
            }
        grouped[pid]["predicted_total_next_horizon"] = round(
            grouped[pid]["predicted_total_next_horizon"] + float(f.predicted_quantity), 2
        )
        grouped[pid]["horizon_days"] += 1

    return list(grouped.values())


@router.get("/{product_id}")
def get_product_forecast(
    product_id: int,
    horizon_days: int = Query(default=14, ge=1, le=30),
    data_source: str = Query(default="all"),
    retrain: bool = Query(default=False),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        return generate_and_save_forecast(
            db,
            product_id=product_id,
            horizon_days=horizon_days,
            data_source=data_source,
            force_retrain=retrain,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/train")
def train_forecasts(
    payload: ForecastTrainRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.product_id:
        try:
            res = generate_and_save_forecast(
                db,
                product_id=payload.product_id,
                horizon_days=payload.horizon_days,
                data_source=payload.data_source,
                force_retrain=True,
            )
            return {"trained_count": 1, "results": [res]}
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    q = db.query(Product).filter(Product.is_active == True)
    if payload.data_source in ("demo", "real"):
        q = q.filter(Product.data_source == payload.data_source)
    top_products = q.order_by(desc(Product.popularity_score)).limit(12).all()

    results = []
    for p in top_products:
        res = generate_and_save_forecast(
            db,
            product_id=p.id,
            horizon_days=payload.horizon_days,
            data_source=payload.data_source,
            force_retrain=True,
        )
        results.append(
            {
                "product_id": p.id,
                "sku": p.sku,
                "product_name": p.name,
                "model_name": res["model_name"],
                "metrics": res["metrics"],
                "is_experimental": res["is_experimental"],
                "total_predicted_demand": res["total_predicted_demand"],
            }
        )
    return {"trained_count": len(results), "results": results}
