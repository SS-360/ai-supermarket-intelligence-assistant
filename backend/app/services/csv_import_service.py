"""Validated CSV Import service for real supermarket products and sales transactions."""

from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from ..models import Category, ImportLog, Inventory, Product, Sale, SaleItem
from ..schemas import ImportReportResponse
from .alert_service import sync_all_alerts
from .inventory_service import add_product_batch


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "category"


def _parse_bool(val: Optional[str]) -> bool:
    return str(val or "").strip().lower() in ("true", "1", "yes", "y")


def import_products_csv(
    db: Session,
    csv_bytes: bytes,
    filename: str,
    uploaded_by: int,
    data_source: str = "real",
) -> ImportReportResponse:
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    required_cols = {"sku", "name", "brand", "category", "price"}
    fieldnames = set(reader.fieldnames or [])
    missing = required_cols - fieldnames
    if missing:
        raise ValueError(f"Missing required CSV columns: {', '.join(sorted(missing))}")

    total_rows = 0
    inserted_rows = 0
    skipped_duplicates = 0
    invalid_rows = 0
    errors: List[str] = []

    categories_cache: Dict[str, Category] = {
        c.name.lower(): c for c in db.query(Category).all()
    }
    existing_skus = {s[0].upper() for s in db.query(Product.sku).all()}

    for row_num, row in enumerate(reader, start=2):
        total_rows += 1
        try:
            sku = (row.get("sku") or "").strip().upper()
            name = (row.get("name") or "").strip()
            brand = (row.get("brand") or "").strip()
            cat_name = (row.get("category") or "").strip()
            unit = (row.get("unit") or "1 unit").strip()
            aisle = (row.get("aisle_location") or "Aisle 1 - General").strip()
            desc = (row.get("description") or "").strip() or None
            price_raw = (row.get("price") or "").strip()

            if not sku or not name or not brand or not cat_name or not price_raw:
                raise ValueError("Required field (sku, name, brand, category, or price) is empty.")
            price = float(price_raw)
            if price <= 0:
                raise ValueError("Price must be greater than 0.")

            reorder_level = int(float(row.get("reorder_level") or 15))
            initial_stock = int(float(row.get("initial_stock") or 0))
            if reorder_level < 0 or initial_stock < 0:
                raise ValueError("Stock quantities cannot be negative.")

            if sku in existing_skus:
                skipped_duplicates += 1
                continue

            cat = categories_cache.get(cat_name.lower())
            if not cat:
                base_slug = _slugify(cat_name)
                slug = base_slug
                suffix = 1
                while db.query(Category).filter(Category.slug == slug).first():
                    suffix += 1
                    slug = f"{base_slug}-{suffix}"
                cat = Category(name=cat_name, slug=slug, aisle_zone=aisle.split("-")[0].strip())
                db.add(cat)
                db.flush()
                categories_cache[cat_name.lower()] = cat

            product = Product(
                sku=sku,
                name=name,
                brand=brand,
                category_id=cat.id,
                description=desc,
                unit=unit,
                price=Decimal(f"{price:.2f}"),
                aisle_location=aisle,
                image_url=(row.get("image_url") or "").strip() or None,
                is_featured=_parse_bool(row.get("is_featured")),
                is_active=True,
                data_source=data_source,
            )
            db.add(product)
            db.flush()

            inv = Inventory(
                product_id=product.id,
                available_quantity=0,
                reorder_level=reorder_level,
            )
            db.add(inv)
            db.flush()

            if initial_stock > 0:
                batch_no = (row.get("batch_number") or f"IMP-{sku}-01").strip()
                exp_raw = (row.get("expiry_date") or "").strip()
                exp_date = (
                    date.fromisoformat(exp_raw)
                    if exp_raw
                    else (date.today() + timedelta(days=180))
                )
                add_product_batch(
                    db,
                    product=product,
                    batch_number=batch_no,
                    quantity=initial_stock,
                    expiry_date=exp_date,
                    performed_by=uploaded_by,
                    movement_type="import",
                    note=f"CSV product import ({filename})",
                    data_source=data_source,
                )

            existing_skus.add(sku)
            inserted_rows += 1
        except Exception as exc:
            invalid_rows += 1
            if len(errors) < 25:
                errors.append(f"Row {row_num}: {exc}")

    sync_all_alerts(db)
    log = ImportLog(
        import_type="products",
        filename=filename,
        uploaded_by=uploaded_by,
        total_rows=total_rows,
        inserted_rows=inserted_rows,
        skipped_duplicates=skipped_duplicates,
        invalid_rows=invalid_rows,
        error_summary="\n".join(errors) if errors else None,
        data_source=data_source,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return ImportReportResponse(
        import_id=log.id,
        import_type=log.import_type,
        filename=log.filename,
        total_rows=total_rows,
        inserted_rows=inserted_rows,
        skipped_duplicates=skipped_duplicates,
        invalid_rows=invalid_rows,
        errors=errors,
        data_source=data_source,
        created_at=log.created_at,
    )


def import_sales_csv(
    db: Session,
    csv_bytes: bytes,
    filename: str,
    uploaded_by: int,
    data_source: str = "real",
) -> ImportReportResponse:
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    required_cols = {"transaction_code", "sale_date", "sku", "quantity", "unit_price"}
    fieldnames = set(reader.fieldnames or [])
    missing = required_cols - fieldnames
    if missing:
        raise ValueError(f"Missing required CSV columns: {', '.join(sorted(missing))}")

    total_rows = 0
    inserted_rows = 0
    skipped_duplicates = 0
    invalid_rows = 0
    errors: List[str] = []

    sku_map: Dict[str, Product] = {p.sku.upper(): p for p in db.query(Product).all()}
    existing_tx_codes = {t[0] for t in db.query(Sale.transaction_code).all()}
    pending_tx: Dict[str, Dict] = {}

    for row_num, row in enumerate(reader, start=2):
        total_rows += 1
        try:
            tx_code = (row.get("transaction_code") or "").strip()
            sale_date_str = (row.get("sale_date") or "").strip()
            sku = (row.get("sku") or "").strip().upper()
            qty_raw = (row.get("quantity") or "").strip()
            price_raw = (row.get("unit_price") or "").strip()
            disc_raw = (row.get("discount_amount") or "0").strip()

            if not tx_code or not sale_date_str or not sku or not qty_raw or not price_raw:
                raise ValueError("Missing required sales fields.")
            if tx_code in existing_tx_codes:
                skipped_duplicates += 1
                continue

            product = sku_map.get(sku)
            if not product:
                raise ValueError(f"Unknown SKU '{sku}'. Import products before sales.")

            qty = int(float(qty_raw))
            unit_price = float(price_raw)
            disc_amt = float(disc_raw or 0.0)
            if qty <= 0 or unit_price <= 0 or disc_amt < 0:
                raise ValueError("Invalid quantity, unit_price, or discount_amount.")

            try:
                sale_dt = datetime.fromisoformat(sale_date_str)
            except ValueError:
                sale_dt = datetime.strptime(sale_date_str, "%Y-%m-%d")

            if tx_code not in pending_tx:
                pending_tx[tx_code] = {
                    "sale_date": sale_dt,
                    "payment_method": (row.get("payment_method") or "UPI").strip(),
                    "channel": (row.get("channel") or "in_store_pos").strip(),
                    "items": [],
                }
            pending_tx[tx_code]["items"].append(
                {
                    "product": product,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "discount_amount": disc_amt,
                }
            )
            inserted_rows += 1
        except Exception as exc:
            invalid_rows += 1
            if len(errors) < 25:
                errors.append(f"Row {row_num}: {exc}")

    for tx_code, info in pending_tx.items():
        subtotal = sum(i["unit_price"] * i["quantity"] for i in info["items"])
        discount = sum(i["discount_amount"] for i in info["items"])
        total_amt = max(0.0, subtotal - discount)
        total_qty = sum(i["quantity"] for i in info["items"])

        sale = Sale(
            transaction_code=tx_code,
            channel=info["channel"],
            total_items=total_qty,
            subtotal=Decimal(f"{subtotal:.2f}"),
            discount_amount=Decimal(f"{discount:.2f}"),
            total_amount=Decimal(f"{total_amt:.2f}"),
            payment_method=info["payment_method"],
            sale_date=info["sale_date"],
            data_source=data_source,
        )
        db.add(sale)
        db.flush()

        for item in info["items"]:
            lt = max(0.0, item["unit_price"] * item["quantity"] - item["discount_amount"])
            db.add(
                SaleItem(
                    sale_id=sale.id,
                    product_id=item["product"].id,
                    quantity=item["quantity"],
                    unit_price=Decimal(f"{item['unit_price']:.2f}"),
                    discount_amount=Decimal(f"{item['discount_amount']:.2f}"),
                    line_total=Decimal(f"{lt:.2f}"),
                )
            )
            item["product"].popularity_score += item["quantity"]

    log = ImportLog(
        import_type="sales",
        filename=filename,
        uploaded_by=uploaded_by,
        total_rows=total_rows,
        inserted_rows=inserted_rows,
        skipped_duplicates=skipped_duplicates,
        invalid_rows=invalid_rows,
        error_summary="\n".join(errors) if errors else None,
        data_source=data_source,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return ImportReportResponse(
        import_id=log.id,
        import_type=log.import_type,
        filename=log.filename,
        total_rows=total_rows,
        inserted_rows=inserted_rows,
        skipped_duplicates=skipped_duplicates,
        invalid_rows=invalid_rows,
        errors=errors,
        data_source=data_source,
        created_at=log.created_at,
    )
