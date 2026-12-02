"""
Database Initialization & Optional Demo Seeding Script.

Usage:
    python database/init_db.py --with-demo --train-ml
"""

from __future__ import annotations

import argparse
import csv
import os
import secrets
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_engine.recommendations.apriori_engine import run_apriori_mining
from backend.app.auth.security import hash_password
from backend.app.config import get_settings
from backend.app.database import Base, SessionLocal, engine
from backend.app.models import (
    Category,
    Inventory,
    Offer,
    Product,
    ProductBatch,
    Sale,
    SaleItem,
    User,
)
from backend.app.services.alert_service import sync_all_alerts
from backend.app.services.inventory_service import recalculate_product_inventory
from database.generate_demo_dataset import CATEGORIES
from ml_engine.forecasting.predict import generate_and_save_forecast

DEMO_DIR = ROOT_DIR / "datasets" / "demo"


def ensure_users(db) -> None:
    settings = get_settings()
    admin_email = settings.DEFAULT_ADMIN_EMAIL.lower().strip()
    existing_admin = db.query(User).filter(User.email == admin_email).first()
    if not existing_admin:
        raw_pw = settings.DEFAULT_ADMIN_PASSWORD.strip()
        if not raw_pw or "CHANGE_ME" in raw_pw:
            raw_pw = os.environ.get("INIT_ADMIN_PASSWORD") or "Admin@FreshMart2026"
            print(
                f"[INIT] Seeded development admin account '{admin_email}' "
                f"(configure DEFAULT_ADMIN_PASSWORD in .env for production)."
            )
        admin = User(
            full_name="Store Manager Admin",
            email=admin_email,
            password_hash=hash_password(raw_pw),
            role="admin",
            phone="+91-9876543210",
            address="FreshMart Headquarters, Sivakasi / Virudhunagar",
            is_active=True,
        )
        db.add(admin)

    demo_cust_email = "customer@freshmart.app"
    if not db.query(User).filter(User.email == demo_cust_email).first():
        cust_pw = os.environ.get("INIT_DEMO_CUSTOMER_PASSWORD") or "Customer@123"
        db.add(
            User(
                full_name="Demo Shopper",
                email=demo_cust_email,
                password_hash=hash_password(cust_pw),
                role="customer",
                phone="+91-9000011111",
                address="12 Gandhi Road, Demo Nagar",
                is_active=True,
            )
        )
    db.commit()


def load_demo_dataset(db) -> None:
    # 1. Categories
    cat_map = {c.name: c for c in db.query(Category).all()}
    for cname, cslug, cdesc, aisle_zone, *_ in CATEGORIES:
        if cname not in cat_map:
            c = Category(
                name=cname, slug=cslug, description=cdesc, aisle_zone=aisle_zone
            )
            db.add(c)
            db.flush()
            cat_map[cname] = c
    db.commit()

    # 2. Products
    prod_by_sku = {p.sku: p for p in db.query(Product).all()}
    with open(DEMO_DIR / "products_demo.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            sku = row["sku"].strip()
            if sku in prod_by_sku:
                continue
            p = Product(
                sku=sku,
                name=row["name"].strip(),
                brand=row["brand"].strip(),
                category_id=cat_map[row["category"].strip()].id,
                description=row["description"].strip(),
                unit=row["unit"].strip(),
                price=Decimal(row["price"]),
                aisle_location=row["aisle_location"].strip(),
                image_url=row["image_url"].strip(),
                is_featured=row["is_featured"].lower() == "true",
                is_active=True,
                popularity_score=int(row["popularity_score"]),
                data_source="demo",
            )
            db.add(p)
            db.flush()
            db.add(
                Inventory(
                    product_id=p.id,
                    available_quantity=0,
                    reorder_level=int(row["reorder_level"]),
                    last_restocked_at=datetime.now(),
                )
            )
            prod_by_sku[sku] = p
    db.commit()

    # 3. Batches
    existing_batches = {
        (b.product_id, b.batch_number) for b in db.query(ProductBatch).all()
    }
    with open(DEMO_DIR / "batches_demo.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            p = prod_by_sku[row["sku"].strip()]
            bno = row["batch_number"].strip()
            if (p.id, bno) in existing_batches:
                continue
            exp_date = date.fromisoformat(row["expiry_date"])
            db.add(
                ProductBatch(
                    product_id=p.id,
                    batch_number=bno,
                    quantity=int(row["quantity"]),
                    initial_quantity=int(row["initial_quantity"]),
                    cost_price=Decimal(row["cost_price"]),
                    manufactured_date=date.fromisoformat(row["manufactured_date"]),
                    expiry_date=exp_date,
                    is_expired=(row["is_expired"].lower() == "true") or (exp_date < date.today()),
                    data_source="demo",
                )
            )
    db.commit()

    for p in prod_by_sku.values():
        recalculate_product_inventory(db, p.id)
    db.commit()

    # 4. Offers
    if db.query(Offer).filter(Offer.data_source == "demo").count() == 0:
        with open(DEMO_DIR / "offers_demo.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                sku = row["sku"].strip()
                cat = row["category"].strip()
                db.add(
                    Offer(
                        title=row["title"].strip(),
                        description=row["description"].strip(),
                        product_id=prod_by_sku[sku].id if sku else None,
                        category_id=cat_map[cat].id if cat else None,
                        discount_type=row["discount_type"].strip(),
                        discount_value=Decimal(row["discount_value"]),
                        min_quantity=int(row["min_quantity"]),
                        start_date=datetime.fromisoformat(row["start_date"]),
                        end_date=datetime.fromisoformat(row["end_date"]),
                        is_active=row["is_active"].lower() == "true",
                        data_source="demo",
                    )
                )
        db.commit()

    # 5. Historical Sales (batched for fast loading)
    if db.query(Sale).filter(Sale.data_source == "demo").count() == 0:
        grouped = {}
        with open(DEMO_DIR / "sales_demo.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                grouped.setdefault(row["transaction_code"], []).append(row)

        for tx_code, items in grouped.items():
            first = items[0]
            subtotal = sum(float(i["unit_price"]) * int(i["quantity"]) for i in items)
            total_items = sum(int(i["quantity"]) for i in items)
            sale = Sale(
                transaction_code=tx_code,
                channel=first["channel"],
                total_items=total_items,
                subtotal=Decimal(f"{subtotal:.2f}"),
                discount_amount=Decimal("0.00"),
                total_amount=Decimal(f"{subtotal:.2f}"),
                payment_method=first["payment_method"],
                sale_date=datetime.fromisoformat(first["sale_date"]),
                data_source="demo",
            )
            db.add(sale)
            db.flush()
            for it in items:
                p = prod_by_sku[it["sku"].strip()]
                lt = float(it["unit_price"]) * int(it["quantity"])
                db.add(
                    SaleItem(
                        sale_id=sale.id,
                        product_id=p.id,
                        quantity=int(it["quantity"]),
                        unit_price=Decimal(it["unit_price"]),
                        discount_amount=Decimal("0.00"),
                        line_total=Decimal(f"{lt:.2f}"),
                    )
                )
        db.commit()

    # 6. Sync Alerts & Mine Apriori Rules
    alert_res = sync_all_alerts(db)
    db.commit()
    print(f"[INIT] Alerts synced: {alert_res}")

    apriori_res = run_apriori_mining(db, data_source="demo")
    print(f"[INIT] Apriori rules mined: {apriori_res}")


def main():
    parser = argparse.ArgumentParser(description="Initialize database tables and optional demo data.")
    parser.add_argument("--with-demo", action="store_true", help="Load synthetic demo dataset")
    parser.add_argument("--train-ml", action="store_true", help="Pre-train XGBoost/baseline models on top products")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_users(db)
        if args.with_demo:
            load_demo_dataset(db)
        if args.train_ml:
            top_prods = (
                db.query(Product)
                .filter(Product.is_active == True)
                .order_by(Product.popularity_score.desc())
                .limit(10)
                .all()
            )
            for p in top_prods:
                res = generate_and_save_forecast(db, product_id=p.id, horizon_days=14, data_source="all", force_retrain=True)
                print(
                    f"[ML] {p.sku} ({p.name}): {res['model_name']} | "
                    f"RMSE={res['metrics'].get('rmse')} MAE={res['metrics'].get('mae')} MAPE={res['metrics'].get('mape')}%"
                )
    finally:
        db.close()


if __name__ == "__main__":
    main()
