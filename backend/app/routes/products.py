"""Product catalog browsing, search/filtering, admin CRUD, and safe image uploads."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from ..auth import require_admin
from ..config import BACKEND_DIR, get_settings
from ..database import get_db
from ..models import Category, Inventory, Product, SaleItem, User
from ..schemas import ProductCreate, ProductListResponse, ProductResponse, ProductUpdate
from ..services.alert_service import sync_all_alerts
from ..services.audit_service import log_audit_event
from ..services.inventory_service import add_product_batch, mark_expired_batches
from ..services.offer_service import get_active_offers_map
from ..services.product_service import search_products, serialize_product

router = APIRouter(prefix="/api/products", tags=["Products"])
settings = get_settings()
UPLOAD_DIR = BACKEND_DIR / "uploads" / "products"
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
ALLOWED_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/svg+xml",
}


@router.get("", response_model=ProductListResponse)
def list_products(
    q: Optional[str] = Query(default=None, max_length=120),
    category_id: Optional[int] = Query(default=None, gt=0),
    category_slug: Optional[str] = Query(default=None),
    brand: Optional[str] = Query(default=None),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    featured_only: bool = Query(default=False),
    in_stock_only: bool = Query(default=False),
    on_offer_only: bool = Query(default=False),
    include_inactive: bool = Query(default=False),
    data_source: Optional[str] = Query(default=None),
    sort_by: str = Query(default="popularity"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=200),
    db: Session = Depends(get_db),
):
    mark_expired_batches(db)
    items, total, brands = search_products(
        db,
        q=q,
        category_id=category_id,
        category_slug=category_slug,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        featured_only=featured_only,
        in_stock_only=in_stock_only,
        on_offer_only=on_offer_only,
        include_inactive=include_inactive,
        data_source=data_source,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return ProductListResponse(
        items=items, total=total, page=page, page_size=page_size, brands=brands
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    mark_expired_batches(db)
    product = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.id == product_id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    by_product, by_category = get_active_offers_map(db)
    return serialize_product(product, by_product, by_category)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sku = payload.sku.strip().upper()
    if db.query(Product).filter(Product.sku == sku).first():
        raise HTTPException(status_code=409, detail=f"SKU '{sku}' already exists.")
    if not db.query(Category).filter(Category.id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Selected category does not exist.")

    product = Product(
        sku=sku,
        name=payload.name.strip(),
        brand=payload.brand.strip(),
        category_id=payload.category_id,
        description=payload.description,
        unit=payload.unit.strip(),
        price=Decimal(f"{payload.price:.2f}"),
        aisle_location=payload.aisle_location.strip(),
        image_url=payload.image_url,
        is_featured=payload.is_featured,
        is_active=payload.is_active,
        data_source=payload.data_source,
    )
    db.add(product)
    db.flush()

    inv = Inventory(
        product_id=product.id,
        available_quantity=0,
        reorder_level=payload.reorder_level,
    )
    db.add(inv)
    db.flush()

    if payload.initial_stock > 0:
        exp_date = (
            date.fromisoformat(payload.initial_expiry_date)
            if payload.initial_expiry_date
            else (date.today() + timedelta(days=180))
        )
        batch_no = payload.initial_batch_number or f"B-{sku}-01"
        add_product_batch(
            db,
            product=product,
            batch_number=batch_no,
            quantity=payload.initial_stock,
            expiry_date=exp_date,
            performed_by=admin.id,
            movement_type="restock",
            note="Initial stock on product creation",
            data_source=payload.data_source,
        )

    sync_all_alerts(db, product_id=product.id)
    log_audit_event(
        db,
        action="PRODUCT_CREATE",
        entity_type="product",
        entity_id=product.id,
        user_id=admin.id,
        details=f"Created {sku} ({product.name})",
    )
    db.commit()

    db.refresh(product)
    product = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.id == product.id)
        .first()
    )
    by_product, by_category = get_active_offers_map(db)
    return serialize_product(product, by_product, by_category)


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.id == product_id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    if payload.category_id is not None:
        if not db.query(Category).filter(Category.id == payload.category_id).first():
            raise HTTPException(status_code=404, detail="Category not found.")
        product.category_id = payload.category_id
    if payload.name is not None:
        product.name = payload.name.strip()
    if payload.brand is not None:
        product.brand = payload.brand.strip()
    if payload.description is not None:
        product.description = payload.description
    if payload.unit is not None:
        product.unit = payload.unit.strip()
    if payload.price is not None:
        product.price = Decimal(f"{payload.price:.2f}")
    if payload.aisle_location is not None:
        product.aisle_location = payload.aisle_location.strip()
    if payload.image_url is not None:
        product.image_url = payload.image_url
    if payload.is_featured is not None:
        product.is_featured = payload.is_featured
    if payload.is_active is not None:
        product.is_active = payload.is_active
    if payload.reorder_level is not None and product.inventory:
        product.inventory.reorder_level = payload.reorder_level

    sync_all_alerts(db, product_id=product.id)
    log_audit_event(
        db,
        action="PRODUCT_UPDATE",
        entity_type="product",
        entity_id=product.id,
        user_id=admin.id,
        details=f"Updated {product.sku}",
    )
    db.commit()
    db.refresh(product)
    by_product, by_category = get_active_offers_map(db)
    return serialize_product(product, by_product, by_category)


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
def delete_product(
    product_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    has_sales = db.query(SaleItem).filter(SaleItem.product_id == product_id).count() > 0
    if has_sales:
        product.is_active = False
        msg = "Product has historical sales; marked inactive to preserve accounting integrity."
    else:
        db.delete(product)
        msg = "Product permanently deleted."

    log_audit_event(
        db,
        action="PRODUCT_DELETE",
        entity_type="product",
        entity_id=product_id,
        user_id=admin.id,
        details=msg,
    )
    db.commit()
    return {"message": msg}


@router.post("/{product_id}/image")
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image extension. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported image MIME type.")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 5 MB upload limit.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{product.sku}_{uuid.uuid4().hex[:8]}{ext}"
    target = UPLOAD_DIR / safe_name
    target.write_bytes(content)

    product.image_url = f"/uploads/products/{safe_name}"
    log_audit_event(
        db,
        action="PRODUCT_IMAGE_UPLOAD",
        entity_type="product",
        entity_id=product.id,
        user_id=admin.id,
        details=f"Uploaded {safe_name}",
    )
    db.commit()
    return {"image_url": product.image_url}
