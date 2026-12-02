"""Pytest fixtures providing an isolated database and authenticated FastAPI TestClient."""

from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ["APP_ENV"] = "test"
os.environ["LLM_PROVIDER"] = "demo"
os.environ["JWT_SECRET_KEY"] = "test-suite-jwt-secret-key-at-least-32-characters-long"

from app.auth.security import create_access_token, hash_password
from app.database import Base, get_db
from app.main import app
from app.models import (
    Category,
    Inventory,
    Offer,
    Product,
    ProductBatch,
    Recommendation,
    Sale,
    SaleItem,
    User,
)
from app.services.inventory_service import recalculate_product_inventory


@pytest.fixture(scope="module")
def db_session_factory(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("db") / "test_supermarket.db"
    test_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_engine(test_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    # Seed representative data for automated tests
    db = TestingSessionLocal()
    try:
        admin = User(
            full_name="Test Admin",
            email="admin@freshmart.app",
            password_hash=hash_password("AdminPass123!"),
            role="admin",
            is_active=True,
        )
        customer = User(
            full_name="Test Customer",
            email="customer@freshmart.app",
            password_hash=hash_password("CustPass123!"),
            role="customer",
            is_active=True,
        )
        db.add_all([admin, customer])
        db.flush()

        cat_dairy = Category(name="Dairy & Bakery", slug="dairy-bakery", aisle_zone="Aisle 1")
        cat_grains = Category(name="Rice, Grains & Pulses", slug="rice-grains-pulses", aisle_zone="Aisle 2")
        cat_spreads = Category(name="Breakfast, Sauces & Spreads", slug="breakfast-sauces-spreads", aisle_zone="Aisle 9")
        db.add_all([cat_dairy, cat_grains, cat_spreads])
        db.flush()

        p_milk = Product(
            sku="TST-MILK-01",
            name="Aavin Green Magic Milk",
            brand="Aavin",
            category_id=cat_dairy.id,
            unit="500 ml",
            price=Decimal("28.00"),
            aisle_location="Aisle 1 - Cold Case A",
            is_featured=True,
            popularity_score=300,
            data_source="demo",
        )
        p_bread = Product(
            sku="TST-BREAD-01",
            name="Britannia Whole Wheat Bread",
            brand="Britannia",
            category_id=cat_dairy.id,
            unit="400 g",
            price=Decimal("52.00"),
            aisle_location="Aisle 1 - Bakery Rack",
            is_featured=True,
            popularity_score=250,
            data_source="demo",
        )
        p_butter = Product(
            sku="TST-BUTTER-01",
            name="Amul Pasteurised Butter",
            brand="Amul",
            category_id=cat_dairy.id,
            unit="100 g",
            price=Decimal("58.00"),
            aisle_location="Aisle 1 - Cold Case B",
            is_featured=True,
            popularity_score=200,
            data_source="demo",
        )
        p_rice = Product(
            sku="TST-RICE-01",
            name="Ponni Boiled Rice",
            brand="Udhaiyam",
            category_id=cat_grains.id,
            unit="5 kg",
            price=Decimal("345.00"),
            aisle_location="Aisle 2 - Bay A",
            is_featured=True,
            popularity_score=220,
            data_source="demo",
        )
        p_jam = Product(
            sku="TST-JAM-01",
            name="Kissan Mixed Fruit Jam",
            brand="Kissan",
            category_id=cat_spreads.id,
            unit="500 g",
            price=Decimal("168.00"),
            aisle_location="Aisle 9 - Spreads",
            is_featured=False,
            popularity_score=140,
            data_source="demo",
        )
        db.add_all([p_milk, p_bread, p_butter, p_rice, p_jam])
        db.flush()

        for p, rl in [(p_milk, 20), (p_bread, 15), (p_butter, 15), (p_rice, 10), (p_jam, 12)]:
            db.add(Inventory(product_id=p.id, available_quantity=0, reorder_level=rl))
        db.flush()

        today = date.today()
        # Milk has an expired batch (10 units) AND a fresh batch (40 units)
        db.add(
            ProductBatch(
                product_id=p_milk.id,
                batch_number="B-MILK-EXP",
                quantity=10,
                initial_quantity=10,
                expiry_date=today - timedelta(days=2),
                is_expired=True,
                data_source="demo",
            )
        )
        db.add(
            ProductBatch(
                product_id=p_milk.id,
                batch_number="B-MILK-FRESH",
                quantity=40,
                initial_quantity=40,
                expiry_date=today + timedelta(days=5),  # also expiring soon (<14 days)
                is_expired=False,
                data_source="demo",
            )
        )
        db.add(
            ProductBatch(
                product_id=p_bread.id,
                batch_number="B-BREAD-1",
                quantity=30,
                initial_quantity=30,
                expiry_date=today + timedelta(days=20),
                is_expired=False,
                data_source="demo",
            )
        )
        db.add(
            ProductBatch(
                product_id=p_butter.id,
                batch_number="B-BUTTER-1",
                quantity=8,  # intentionally below reorder_level 15
                initial_quantity=25,
                expiry_date=today + timedelta(days=60),
                is_expired=False,
                data_source="demo",
            )
        )
        db.add(
            ProductBatch(
                product_id=p_rice.id,
                batch_number="B-RICE-1",
                quantity=25,
                initial_quantity=25,
                expiry_date=today + timedelta(days=180),
                is_expired=False,
                data_source="demo",
            )
        )
        db.add(
            ProductBatch(
                product_id=p_jam.id,
                batch_number="B-JAM-1",
                quantity=20,
                initial_quantity=20,
                expiry_date=today + timedelta(days=180),
                is_expired=False,
                data_source="demo",
            )
        )
        db.flush()

        for p in (p_milk, p_bread, p_butter, p_rice, p_jam):
            recalculate_product_inventory(db, p.id)

        # Active & Expired Offers
        now = datetime.now()
        db.add(
            Offer(
                title="Bread Morning Saver",
                product_id=p_bread.id,
                discount_type="percentage",
                discount_value=Decimal("10.00"),
                start_date=now - timedelta(days=2),
                end_date=now + timedelta(days=5),
                is_active=True,
                data_source="demo",
            )
        )
        db.add(
            Offer(
                title="Expired Rice Promo",
                product_id=p_rice.id,
                discount_type="flat",
                discount_value=Decimal("20.00"),
                start_date=now - timedelta(days=10),
                end_date=now - timedelta(days=1),
                is_active=True,  # Should auto-deactivate on lookup
                data_source="demo",
            )
        )

        # 45 days of historical sales for ML forecasting & Apriori tests
        for d in range(45, 0, -1):
            sale_dt = now - timedelta(days=d)
            qty_milk = 4 + (d % 3) + (2 if sale_dt.weekday() >= 5 else 0)
            s = Sale(
                transaction_code=f"TST-TX-{d:03d}",
                total_items=qty_milk + 2,
                subtotal=Decimal("200.00"),
                discount_amount=Decimal("0.00"),
                total_amount=Decimal("200.00"),
                sale_date=sale_dt,
                data_source="demo",
            )
            db.add(s)
            db.flush()
            db.add(
                SaleItem(
                    sale_id=s.id,
                    product_id=p_milk.id,
                    quantity=qty_milk,
                    unit_price=Decimal("28.00"),
                    line_total=Decimal(f"{28 * qty_milk:.2f}"),
                )
            )
            db.add(
                SaleItem(
                    sale_id=s.id,
                    product_id=p_bread.id,
                    quantity=1,
                    unit_price=Decimal("52.00"),
                    line_total=Decimal("52.00"),
                )
            )
            db.add(
                SaleItem(
                    sale_id=s.id,
                    product_id=p_butter.id,
                    quantity=1,
                    unit_price=Decimal("58.00"),
                    line_total=Decimal("58.00"),
                )
            )

        db.add(
            Recommendation(
                product_id=p_bread.id,
                recommended_product_id=p_butter.id,
                support=Decimal("0.600000"),
                confidence=Decimal("0.850000"),
                lift=Decimal("1.9000"),
                rule_source="apriori",
                data_source="demo",
            )
        )
        db.commit()
    finally:
        db.close()

    return TestingSessionLocal


@pytest.fixture()
def db_session(db_session_factory):
    db = db_session_factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session_factory):
    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_headers(db_session):
    admin = db_session.query(User).filter(User.role == "admin").first()
    token = create_access_token(subject=admin.id, role="admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def customer_headers(db_session):
    cust = db_session.query(User).filter(User.role == "customer").first()
    token = create_access_token(subject=cust.id, role="customer")
    return {"Authorization": f"Bearer {token}"}
