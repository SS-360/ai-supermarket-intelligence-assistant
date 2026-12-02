"""Standalone CLI script to train and evaluate forecasting models across top products."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.database import SessionLocal
from backend.app.models import Product
from ml_engine.forecasting.predict import generate_and_save_forecast


def main():
    parser = argparse.ArgumentParser(description="Train demand forecasting models for supermarket products.")
    parser.add_argument("--top", type=int, default=15, help="Number of top products to train")
    parser.add_argument("--horizon", type=int, default=14, help="Forecast horizon in days")
    parser.add_argument("--source", type=str, default="all", choices=["all", "demo", "real"])
    args = parser.parse_args()

    db = SessionLocal()
    try:
        q = db.query(Product).filter(Product.is_active == True)
        if args.source in ("demo", "real"):
            q = q.filter(Product.data_source == args.source)
        products = q.order_by(Product.popularity_score.desc()).limit(args.top).all()

        for p in products:
            res = generate_and_save_forecast(
                db, product_id=p.id, horizon_days=args.horizon, data_source=args.source, force_retrain=True
            )
            m = res["metrics"]
            print(
                f"[{p.sku}] {p.name}: model={res['model_name']} | "
                f"RMSE={m.get('rmse')} MAE={m.get('mae')} MAPE={m.get('mape')}% | "
                f"14d_pred={res['total_predicted_demand']}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
