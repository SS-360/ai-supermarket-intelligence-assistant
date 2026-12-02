"""Dashboard overview KPIs and daily/weekly/monthly sales analytics service."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func
from sqlalchemy.orm import Session, joinedload

from ..config import get_settings
from ..models import Alert, Category, Inventory, Product, ProductBatch, Sale, SaleItem
from .alert_service import sync_all_alerts


def get_dashboard_overview(
    db: Session, data_source: Optional[str] = None
) -> Dict[str, Any]:
    settings = get_settings()
    sync_stats = sync_all_alerts(db)
    if sync_stats["created"] > 0 or sync_stats["auto_resolved"] > 0:
        db.commit()

    prod_q = db.query(Product).filter(Product.is_active == True)
    sale_q = db.query(Sale)
    alert_q = db.query(Alert).filter(Alert.status == "active")
    batch_q = db.query(ProductBatch).filter(ProductBatch.quantity > 0)

    if data_source in ("demo", "real"):
        prod_q = prod_q.filter(Product.data_source == data_source)
        sale_q = sale_q.filter(Sale.data_source == data_source)
        alert_q = alert_q.filter(Alert.data_source == data_source)
        batch_q = batch_q.filter(ProductBatch.data_source == data_source)

    total_products = prod_q.count()
    total_categories = db.query(Category).count()
    total_sales = sale_q.count()
    total_revenue = float(sale_q.with_entities(func.coalesce(func.sum(Sale.total_amount), 0)).scalar() or 0.0)

    inv_q = (
        db.query(Inventory)
        .join(Product, Product.id == Inventory.product_id)
        .filter(Product.is_active == True)
    )
    if data_source in ("demo", "real"):
        inv_q = inv_q.filter(Product.data_source == data_source)

    available_stock = int(
        inv_q.with_entities(func.coalesce(func.sum(Inventory.available_quantity), 0)).scalar() or 0
    )
    low_stock_products = inv_q.filter(Inventory.available_quantity < Inventory.reorder_level).count()

    today = date.today()
    warn_cutoff = today + timedelta(days=settings.EXPIRY_WARNING_DAYS)

    expiring_products = (
        batch_q.filter(
            ProductBatch.is_expired == False,
            ProductBatch.expiry_date >= today,
            ProductBatch.expiry_date <= warn_cutoff,
        )
        .with_entities(ProductBatch.product_id)
        .distinct()
        .count()
    )
    expired_batches = batch_q.filter(
        (ProductBatch.is_expired == True) | (ProductBatch.expiry_date < today)
    ).count()

    recent_sales = (
        sale_q.options(joinedload(Sale.items).joinedload(SaleItem.product))
        .order_by(desc(Sale.sale_date), desc(Sale.id))
        .limit(8)
        .all()
    )

    real_products = db.query(Product).filter(Product.data_source == "real", Product.is_active == True).count()
    demo_products = db.query(Product).filter(Product.data_source == "demo", Product.is_active == True).count()
    real_sales = db.query(Sale).filter(Sale.data_source == "real").count()
    demo_sales = db.query(Sale).filter(Sale.data_source == "demo").count()

    return {
        "total_products": total_products,
        "total_categories": total_categories,
        "total_sales": total_sales,
        "total_revenue": round(total_revenue, 2),
        "available_stock": available_stock,
        "low_stock_products": low_stock_products,
        "expiring_products": expiring_products,
        "expired_batches": expired_batches,
        "active_alerts": alert_q.count(),
        "data_separation": {
            "real_products": real_products,
            "demo_products": demo_products,
            "real_sales": real_sales,
            "demo_sales": demo_sales,
        },
        "recent_transactions": [
            {
                "id": s.id,
                "transaction_code": s.transaction_code,
                "total_items": s.total_items,
                "total_amount": float(s.total_amount),
                "payment_method": s.payment_method,
                "channel": s.channel,
                "sale_date": s.sale_date.isoformat(),
                "data_source": s.data_source,
            }
            for s in recent_sales
        ],
    }


def get_sales_analytics(
    db: Session,
    granularity: str = "daily",
    days: int = 30,
    data_source: Optional[str] = None,
) -> Dict[str, Any]:
    cutoff = datetime.now() - timedelta(days=days)
    sale_q = db.query(Sale).filter(Sale.sale_date >= cutoff)
    if data_source in ("demo", "real"):
        sale_q = sale_q.filter(Sale.data_source == data_source)

    sales = sale_q.order_by(Sale.sale_date.asc()).all()
    buckets: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"period": "", "revenue": 0.0, "transactions": 0, "items": 0})

    for s in sales:
        dt = s.sale_date
        if granularity == "monthly":
            key = dt.strftime("%Y-%m")
        elif granularity == "weekly":
            iso_year, iso_week, _ = dt.isocalendar()
            key = f"{iso_year}-W{iso_week:02d}"
        else:
            key = dt.strftime("%Y-%m-%d")
        buckets[key]["period"] = key
        buckets[key]["revenue"] = round(buckets[key]["revenue"] + float(s.total_amount), 2)
        buckets[key]["transactions"] += 1
        buckets[key]["items"] += int(s.total_items)

    series = sorted(buckets.values(), key=lambda x: x["period"])

    # Product-wise top sales
    item_q = (
        db.query(
            Product.id,
            Product.sku,
            Product.name,
            Product.brand,
            Category.name.label("category_name"),
            func.sum(SaleItem.quantity).label("units_sold"),
            func.sum(SaleItem.line_total).label("revenue"),
            Product.data_source,
        )
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, Sale.id == SaleItem.sale_id)
        .join(Category, Category.id == Product.category_id)
        .filter(Sale.sale_date >= cutoff)
    )
    if data_source in ("demo", "real"):
        item_q = item_q.filter(Sale.data_source == data_source)

    top_rows = (
        item_q.group_by(Product.id, Product.sku, Product.name, Product.brand, Category.name, Product.data_source)
        .order_by(desc("revenue"))
        .limit(15)
        .all()
    )

    # Category-wise breakdown
    cat_q = (
        db.query(
            Category.name,
            func.sum(SaleItem.quantity).label("units_sold"),
            func.sum(SaleItem.line_total).label("revenue"),
        )
        .join(Product, Product.category_id == Category.id)
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(Sale.sale_date >= cutoff)
    )
    if data_source in ("demo", "real"):
        cat_q = cat_q.filter(Sale.data_source == data_source)
    cat_rows = cat_q.group_by(Category.name).order_by(desc("revenue")).all()

    return {
        "granularity": granularity,
        "days": days,
        "data_source": data_source or "all",
        "series": series,
        "top_products": [
            {
                "product_id": r.id,
                "sku": r.sku,
                "name": r.name,
                "brand": r.brand,
                "category_name": r.category_name,
                "units_sold": int(r.units_sold or 0),
                "revenue": round(float(r.revenue or 0.0), 2),
                "data_source": r.data_source,
            }
            for r in top_rows
        ],
        "category_breakdown": [
            {
                "category": r.name,
                "units_sold": int(r.units_sold or 0),
                "revenue": round(float(r.revenue or 0.0), 2),
            }
            for r in cat_rows
        ],
    }
