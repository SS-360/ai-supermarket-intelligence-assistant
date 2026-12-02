"""Load saved demand forecasting models, generate future forecasts, and persist to DB."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.models import Forecast, Product

from .preprocess import FEATURE_COLUMNS, load_daily_product_sales
from .train import MODELS_DIR, train_product_forecast_model


def load_or_train_artifact(
    db: Session, product_id: int, data_source: str = "all", force_retrain: bool = False
) -> Dict[str, Any]:
    path = MODELS_DIR / f"forecast_product_{product_id}.joblib"
    if path.exists() and not force_retrain:
        artifact = joblib.load(path)
        if artifact.get("data_source") == data_source:
            return artifact
    return train_product_forecast_model(db, product_id=product_id, data_source=data_source, save_model=True)


def generate_and_save_forecast(
    db: Session,
    product_id: int,
    horizon_days: int = 14,
    data_source: str = "all",
    force_retrain: bool = False,
) -> Dict[str, Any]:
    """
    Generate multi-step future demand predictions iteratively using lag updates,
    save rows into `forecasts`, and return forecast series + backtest comparison + error metrics.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise ValueError(f"Product ID {product_id} not found.")

    artifact = load_or_train_artifact(
        db, product_id=product_id, data_source=data_source, force_retrain=force_retrain
    )
    daily = load_daily_product_sales(db, product_id=product_id, data_source=data_source)

    start_date = date.today()
    history_y = list(daily["y"].values) if not daily.empty else [0.0] * 14
    base_idx = float(len(history_y))
    model_name = artifact["model_name"]
    is_experimental = bool(artifact["is_experimental"])
    res_std = float(artifact.get("residual_std", 1.5))
    metrics = artifact.get("metrics", {})

    predictions: List[Dict[str, Any]] = []

    for step in range(horizon_days):
        f_date = start_date + timedelta(days=step)
        if is_experimental:
            pred_val = max(0.0, float(artifact.get("fallback_daily_mean", 0.0)))
        else:
            lag_1 = history_y[-1] if len(history_y) >= 1 else 0.0
            lag_7 = history_y[-7] if len(history_y) >= 7 else lag_1
            lag_14 = history_y[-14] if len(history_y) >= 14 else lag_7
            tail_7 = history_y[-7:] if len(history_y) >= 1 else [0.0]
            tail_14 = history_y[-14:] if len(history_y) >= 1 else [0.0]

            row = pd.DataFrame(
                [
                    {
                        "day_of_week": f_date.weekday(),
                        "is_weekend": int(f_date.weekday() >= 5),
                        "day_of_month": f_date.day,
                        "is_payday": int(f_date.day <= 5),
                        "month": f_date.month,
                        "day_idx": base_idx + step,
                        "lag_1": float(lag_1),
                        "lag_7": float(lag_7),
                        "lag_14": float(lag_14),
                        "rolling_mean_7": float(np.mean(tail_7)),
                        "rolling_mean_14": float(np.mean(tail_14)),
                        "rolling_std_7": float(np.std(tail_7)) if len(tail_7) > 1 else 0.0,
                    }
                ]
            )
            pred_val = max(0.0, float(artifact["model"].predict(row[FEATURE_COLUMNS].values)[0]))

        history_y.append(pred_val)
        low_b = max(0.0, pred_val - 1.28 * res_std)
        high_b = max(pred_val, pred_val + 1.28 * res_std)
        predictions.append(
            {
                "forecast_date": f_date.isoformat(),
                "predicted_quantity": round(pred_val, 2),
                "lower_bound": round(low_b, 2),
                "upper_bound": round(high_b, 2),
            }
        )

        # Upsert into forecasts table
        existing = (
            db.query(Forecast)
            .filter(
                Forecast.product_id == product_id,
                Forecast.forecast_date == f_date,
                Forecast.model_name == model_name,
            )
            .first()
        )
        rmse_d = Decimal(str(metrics["rmse"])) if metrics.get("rmse") is not None else None
        mae_d = Decimal(str(metrics["mae"])) if metrics.get("mae") is not None else None
        mape_d = Decimal(str(metrics["mape"])) if metrics.get("mape") is not None else None
        src_tag = "demo" if data_source == "demo" or product.data_source == "demo" else "real"

        if existing:
            existing.predicted_quantity = Decimal(f"{pred_val:.2f}")
            existing.lower_bound = Decimal(f"{low_b:.2f}")
            existing.upper_bound = Decimal(f"{high_b:.2f}")
            existing.rmse = rmse_d
            existing.mae = mae_d
            existing.mape = mape_d
            existing.is_experimental = is_experimental
            existing.generated_at = datetime.now()
        else:
            db.add(
                Forecast(
                    product_id=product_id,
                    forecast_date=f_date,
                    predicted_quantity=Decimal(f"{pred_val:.2f}"),
                    lower_bound=Decimal(f"{low_b:.2f}"),
                    upper_bound=Decimal(f"{high_b:.2f}"),
                    model_name=model_name,
                    rmse=rmse_d,
                    mae=mae_d,
                    mape=mape_d,
                    is_experimental=is_experimental,
                    data_source=src_tag,
                )
            )

    db.commit()

    recent_actuals = [
        {"date": r_ds.isoformat(), "actual": round(float(r_y), 2)}
        for r_ds, r_y in zip(daily["ds"].tail(30), daily["y"].tail(30))
    ] if not daily.empty else []

    return {
        "product_id": product.id,
        "sku": product.sku,
        "product_name": product.name,
        "model_name": model_name,
        "is_experimental": is_experimental,
        "experimental_note": (
            f"Insufficient historical data ({artifact.get('history_days', 0)} days, "
            f"{artifact.get('nonzero_days', 0)} active sales days). Forecast uses experimental baseline."
            if is_experimental
            else None
        ),
        "metrics": metrics,
        "baseline_metrics": artifact.get("baseline_metrics"),
        "xgboost_metrics": artifact.get("xgboost_metrics"),
        "validation_comparison": artifact.get("validation_comparison", []),
        "recent_actuals": recent_actuals,
        "forecasts": predictions,
        "total_predicted_demand": round(sum(p["predicted_quantity"] for p in predictions), 2),
        "trained_at": artifact.get("trained_at"),
    }
