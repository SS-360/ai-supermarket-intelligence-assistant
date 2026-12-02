"""Transactional sales creation and FEFO stock deduction service."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from ..models import Product, Sale, SaleItem
from ..schemas import SaleCreateRequest, SaleItemResponse, SaleResponse
from .alert_service import sync_all_alerts
from .inventory_service import deduct_stock_fefo
from .offer_service import compute_discounted_price, get_active_offers_map, get_best_offer_for_product


def record_sale(
    db: Session,
    payload: SaleCreateRequest,
    customer_id: Optional[int] = None,
    performed_by: Optional[int] = None,
) -> Sale:
    """
    Create a sale transaction atomically:
    - Validates product availability (excluding expired batches)
    - Applies active offers
    - Deducts stock via FEFO
    - Records Sale & SaleItem rows
    - Syncs low-stock & expiry alerts
    """
    by_product, by_category = get_active_offers_map(db)
    tx_code = f"TX-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"

    sale = Sale(
        transaction_code=tx_code,
        customer_id=customer_id,
        channel=payload.channel,
        payment_method=payload.payment_method,
        sale_date=datetime.now(),
        data_source=payload.data_source,
    )
    db.add(sale)
    db.flush()

    total_items = 0
    subtotal = Decimal("0.00")
    total_discount = Decimal("0.00")

    for line in payload.items:
        product = db.query(Product).filter(Product.id == line.product_id, Product.is_active == True).first()
        if not product:
            raise ValueError(f"Product ID {line.product_id} not found or inactive.")

        deductions = deduct_stock_fefo(
            db,
            product_id=product.id,
            quantity_needed=line.quantity,
            performed_by=performed_by,
            movement_type="sale",
            note=f"Sale {tx_code}",
        )
        batch_id = deductions[0][0] if deductions else None

        unit_price = float(product.price)
        offer = get_best_offer_for_product(product, by_product, by_category)
        disc_unit, _ = compute_discounted_price(unit_price, offer)
        unit_disc = max(0.0, unit_price - disc_unit)
        line_disc = round(unit_disc * line.quantity, 2)
        line_sub = round(unit_price * line.quantity, 2)
        line_tot = round(line_sub - line_disc, 2)

        db.add(
            SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                batch_id=batch_id,
                quantity=line.quantity,
                unit_price=Decimal(f"{unit_price:.2f}"),
                discount_amount=Decimal(f"{line_disc:.2f}"),
                line_total=Decimal(f"{line_tot:.2f}"),
            )
        )

        product.popularity_score += line.quantity
        total_items += line.quantity
        subtotal += Decimal(f"{line_sub:.2f}")
        total_discount += Decimal(f"{line_disc:.2f}")

    sale.total_items = total_items
    sale.subtotal = subtotal
    sale.discount_amount = total_discount
    sale.total_amount = subtotal - total_discount
    db.flush()

    for line in payload.items:
        sync_all_alerts(db, product_id=line.product_id)

    db.commit()
    db.refresh(sale)
    return (
        db.query(Sale)
        .options(joinedload(Sale.items).joinedload(SaleItem.product))
        .filter(Sale.id == sale.id)
        .first()
    )


def serialize_sale(sale: Sale) -> SaleResponse:
    return SaleResponse(
        id=sale.id,
        transaction_code=sale.transaction_code,
        customer_id=sale.customer_id,
        channel=sale.channel,
        total_items=sale.total_items,
        subtotal=float(sale.subtotal),
        discount_amount=float(sale.discount_amount),
        total_amount=float(sale.total_amount),
        payment_method=sale.payment_method,
        sale_date=sale.sale_date,
        data_source=sale.data_source,
        items=[
            SaleItemResponse(
                id=it.id,
                product_id=it.product_id,
                product_name=it.product.name if it.product else f"Product #{it.product_id}",
                sku=it.product.sku if it.product else "",
                quantity=it.quantity,
                unit_price=float(it.unit_price),
                discount_amount=float(it.discount_amount),
                line_total=float(it.line_total),
            )
            for it in sale.items
        ],
    )
