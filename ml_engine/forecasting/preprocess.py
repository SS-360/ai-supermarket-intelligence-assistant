"""Preprocessing, daily aggregation, lag/calendar feature engineering, and chronological split."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Tuple

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.models import Sale, SaleItem

FEATURE_COLUMNS = [
    "day_of_week",
    "is_weekend",
    "day_of_month",
    "is_payday",
    "month",
    "day_idx",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_std_7",
]


def load_daily_product_sales(
    db: Session, product_id: int, data_source: str = "all"
) -> pd.DataFrame:
    """
    Aggregate historical sales into continuous daily quantity series for a product.
    Zero-sale days between first and last observed store sale dates are filled with 0.
    """
    query = (
        db.query(Sale.sale_date, SaleItem.quantity)
        .join(SaleItem, SaleItem.sale_id == Sale.id)
        .filter(SaleItem.product_id == product_id)
    )
    if data_source in ("demo", "real"):
        query = query.filter(Sale.data_source == data_source)

    rows = query.all()
    if not rows:
        return pd.DataFrame(columns=["ds", "y"])

    df = pd.DataFrame(
        [{"ds": r.sale_date.date(), "y": int(r.quantity)} for r in rows]
    )
    daily = df.groupby("ds", as_index=False)["y"].sum()
    min_d = daily["ds"].min()
    max_d = max(daily["ds"].max(), date.today() - timedelta(days=1))
    full_range = pd.date_range(start=min_d, end=max_d, freq="D").date
    full_df = pd.DataFrame({"ds": full_range})
    merged = full_df.merge(daily, on="ds", how="left")
    merged["y"] = merged["y"].fillna(0.0).astype(float)
    return merged.sort_values("ds").reset_index(drop=True)


def build_time_features(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Construct leakage-free lag, rolling, and calendar features."""
    df = daily_df.copy()
    ds_dt = pd.to_datetime(df["ds"])
    df["day_of_week"] = ds_dt.dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["day_of_month"] = ds_dt.dt.day
    df["is_payday"] = (df["day_of_month"] <= 5).astype(int)
    df["month"] = ds_dt.dt.month
    df["day_idx"] = np.arange(len(df), dtype=float)

    # Shift before rolling to strictly prevent target leakage
    shifted = df["y"].shift(1)
    df["lag_1"] = shifted.fillna(0.0)
    df["lag_7"] = df["y"].shift(7).fillna(df["lag_1"])
    df["lag_14"] = df["y"].shift(14).fillna(df["lag_7"])
    df["rolling_mean_7"] = shifted.rolling(window=7, min_periods=1).mean().fillna(0.0)
    df["rolling_mean_14"] = shifted.rolling(window=14, min_periods=1).mean().fillna(0.0)
    df["rolling_std_7"] = shifted.rolling(window=7, min_periods=1).std().fillna(0.0)
    return df


def chronological_split(
    feat_df: pd.DataFrame, test_ratio: float = 0.2, min_test_days: int = 7
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split time-series strictly chronologically without shuffling."""
    n = len(feat_df)
    test_size = max(min_test_days, int(round(n * test_ratio)))
    if test_size >= n - 10:
        test_size = max(1, n // 4)
    split_idx = n - test_size
    return feat_df.iloc[:split_idx].copy(), feat_df.iloc[split_idx:].copy()
