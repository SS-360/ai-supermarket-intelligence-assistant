"""ML Demand Forecasting & Apriori Market Basket Analysis tests."""

import numpy as np

from ai_engine.recommendations.apriori_engine import run_apriori_mining
from app.models import Product
from ml_engine.forecasting.predict import generate_and_save_forecast
from ml_engine.forecasting.preprocess import build_time_features, chronological_split, load_daily_product_sales
from ml_engine.forecasting.train import compute_metrics


def test_forecasting_preprocessing_chronological_split_and_zero_safe_mape(db_session):
    milk = db_session.query(Product).filter(Product.sku == "TST-MILK-01").first()
    daily = load_daily_product_sales(db_session, product_id=milk.id)
    assert len(daily) >= 40
    feat = build_time_features(daily)
    train_df, test_df = chronological_split(feat)
    # Strict chronological split check
    assert train_df["ds"].max() < test_df["ds"].min()

    # Zero-safe MAPE test (contains zeros in y_true)
    metrics = compute_metrics(np.array([0.0, 5.0, 0.0, 10.0]), np.array([1.0, 4.0, 2.0, 12.0]))
    assert metrics["rmse"] is not None
    assert metrics["mae"] is not None
    assert metrics["mape"] == 20.0  # mean(|5-4|/5=20%, |10-12|/10=20%) = 20%
    assert metrics["nonzero_eval_days"] == 2


def test_forecasting_train_and_experimental_flag(db_session):
    milk = db_session.query(Product).filter(Product.sku == "TST-MILK-01").first()
    res = generate_and_save_forecast(db_session, product_id=milk.id, horizon_days=7, force_retrain=True)
    assert res["is_experimental"] is False
    assert len(res["forecasts"]) == 7
    assert res["metrics"]["rmse"] >= 0

    # Product with zero historical sales (Jam) must be flagged experimental
    jam = db_session.query(Product).filter(Product.sku == "TST-JAM-01").first()
    jam_res = generate_and_save_forecast(db_session, product_id=jam.id, horizon_days=7, force_retrain=True)
    assert jam_res["is_experimental"] is True
    assert "Insufficient historical data" in jam_res["experimental_note"]


def test_apriori_mining_real_and_empty_data(db_session):
    res = run_apriori_mining(db_session, min_support=0.2, min_confidence=0.5, min_lift=1.0, data_source="demo")
    assert res["transactions_analyzed"] >= 40
    assert res["rules_saved"] >= 1

    # Real source has no multi-item baskets in test db -> must return 0 rules, never fake rules
    real_res = run_apriori_mining(db_session, data_source="real")
    assert real_res["rules_saved"] == 0
