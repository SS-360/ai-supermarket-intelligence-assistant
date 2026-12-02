"""Train baseline & XGBoost demand forecasting models, evaluate honestly, and persist artifacts."""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sqlalchemy.orm import Session
from xgboost import XGBRegressor

from backend.app.models import Product

from .preprocess import FEATURE_COLUMNS, build_time_features, chronological_split, load_daily_product_sales

MODELS_DIR = Path(__file__).resolve().parents[1] / "saved_models"
MIN_HISTORY_DAYS_FOR_ML = 30
MIN_NONZERO_DAYS_FOR_ML = 10


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Any]:
    """Compute RMSE, MAE, and zero-safe MAPE (masked over y_true > 0)."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(0.0, np.asarray(y_pred, dtype=float))

    rmse = float(root_mean_squared_error(y_true, y_pred))
    mae = float(mean_absolute_error(y_true, y_pred))

    nonzero_mask = y_true > 0
    if int(nonzero_mask.sum()) > 0:
        mape = float(
            np.mean(np.abs((y_true[nonzero_mask] - y_pred[nonzero_mask]) / y_true[nonzero_mask])) * 100.0
        )
    else:
        mape = None

    return {
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "mape": round(mape, 4) if mape is not None else None,
        "nonzero_eval_days": int(nonzero_mask.sum()),
        "total_eval_days": int(len(y_true)),
    }


def train_product_forecast_model(
    db: Session,
    product_id: int,
    data_source: str = "all",
    save_model: bool = True,
) -> Dict[str, Any]:
    """
    Train Baseline (Ridge + 7-day rolling) and XGBoost regressor on a product's chronological history.
    Selects the best model by holdout RMSE; flags insufficient history as experimental.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise ValueError(f"Product ID {product_id} not found.")

    daily = load_daily_product_sales(db, product_id=product_id, data_source=data_source)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    nonzero_days = int((daily["y"] > 0).sum()) if not daily.empty else 0
    total_days = len(daily)

    # Insufficient historical data -> honest experimental moving-average baseline
    if total_days < MIN_HISTORY_DAYS_FOR_ML or nonzero_days < MIN_NONZERO_DAYS_FOR_ML:
        avg_val = float(daily["y"].mean()) if total_days > 0 else 0.0
        eval_metrics = {"rmse": None, "mae": None, "mape": None, "nonzero_eval_days": nonzero_days, "total_eval_days": total_days}
        artifact = {
            "product_id": product_id,
            "sku": product.sku,
            "model_name": "experimental_moving_average",
            "is_experimental": True,
            "fallback_daily_mean": round(avg_val, 4),
            "residual_std": round(float(daily["y"].std()) if total_days > 1 else max(1.0, avg_val * 0.35), 4),
            "metrics": eval_metrics,
            "trained_at": datetime.now().isoformat(),
            "data_source": data_source,
            "history_days": total_days,
            "nonzero_days": nonzero_days,
            "validation_comparison": [],
        }
        if save_model:
            joblib.dump(artifact, MODELS_DIR / f"forecast_product_{product_id}.joblib")
        return artifact

    feat_df = build_time_features(daily)
    # Drop initial warmup rows where lags aren't settled if long enough
    if len(feat_df) > 25:
        feat_df = feat_df.iloc[14:].reset_index(drop=True)

    train_df, test_df = chronological_split(feat_df)
    X_train, y_train = train_df[FEATURE_COLUMNS].values, train_df["y"].values
    X_test, y_test = test_df[FEATURE_COLUMNS].values, test_df["y"].values

    # 1. Baseline Model: Regularized Linear Regression (Ridge)
    baseline = Ridge(alpha=2.0)
    baseline.fit(X_train, y_train)
    base_pred = np.maximum(0.0, baseline.predict(X_test))
    base_metrics = compute_metrics(y_test, base_pred)

    # 2. XGBoost Regressor
    xgb = XGBRegressor(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        objective="reg:squarederror",
    )
    xgb.fit(X_train, y_train)
    xgb_pred = np.maximum(0.0, xgb.predict(X_test))
    xgb_metrics = compute_metrics(y_test, xgb_pred)

    # Pick winner strictly by holdout RMSE (no fabricated preference)
    if xgb_metrics["rmse"] <= base_metrics["rmse"]:
        best_model = xgb
        best_name = "xgboost_regressor"
        best_metrics = xgb_metrics
        best_pred = xgb_pred
    else:
        best_model = baseline
        best_name = "ridge_baseline"
        best_metrics = base_metrics
        best_pred = base_pred

    residuals = y_test - best_pred
    residual_std = float(np.std(residuals)) if len(residuals) > 1 else 1.0

    # Refit chosen model on full available feature set for future horizon projection
    X_all, y_all = feat_df[FEATURE_COLUMNS].values, feat_df["y"].values
    best_model.fit(X_all, y_all)

    validation_comparison: List[Dict[str, Any]] = [
        {
            "date": row_ds.isoformat(),
            "actual": round(float(act), 2),
            "predicted": round(float(pred), 2),
        }
        for row_ds, act, pred in zip(test_df["ds"], y_test, best_pred)
    ]

    artifact = {
        "product_id": product_id,
        "sku": product.sku,
        "model": best_model,
        "model_name": best_name,
        "is_experimental": False,
        "residual_std": round(max(0.5, residual_std), 4),
        "metrics": best_metrics,
        "baseline_metrics": base_metrics,
        "xgboost_metrics": xgb_metrics,
        "trained_at": datetime.now().isoformat(),
        "data_source": data_source,
        "history_days": total_days,
        "nonzero_days": nonzero_days,
        "validation_comparison": validation_comparison,
    }
    if save_model:
        joblib.dump(artifact, MODELS_DIR / f"forecast_product_{product_id}.joblib")
    return artifact
