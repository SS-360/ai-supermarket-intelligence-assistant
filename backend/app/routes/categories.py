"""Category browsing and admin CRUD routes."""

from __future__ import annotations

import re
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..models import Category, Product, User
from ..schemas import CategoryCreate, CategoryResponse, CategoryUpdate

router = APIRouter(prefix="/api/categories", tags=["Categories"])


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "category"


@router.get("", response_model=List[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(Category).order_by(Category.name.asc()).all()
    counts = dict(
        db.query(Product.category_id, func.count(Product.id))
        .filter(Product.is_active == True)
        .group_by(Product.category_id)
        .all()
    )
    return [
        CategoryResponse(
            id=c.id,
            name=c.name,
            slug=c.slug,
            description=c.description,
            aisle_zone=c.aisle_zone,
            image_url=c.image_url,
            product_count=int(counts.get(c.id, 0)),
        )
        for c in cats
    ]


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    name = payload.name.strip()
    if db.query(Category).filter(Category.name.ilike(name)).first():
        raise HTTPException(status_code=409, detail="Category name already exists.")
    slug = _slugify(payload.slug or name)
    if db.query(Category).filter(Category.slug == slug).first():
        raise HTTPException(status_code=409, detail="Category slug already exists.")

    cat = Category(
        name=name,
        slug=slug,
        description=payload.description,
        aisle_zone=payload.aisle_zone,
        image_url=payload.image_url,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return CategoryResponse(
        id=cat.id,
        name=cat.name,
        slug=cat.slug,
        description=cat.description,
        aisle_zone=cat.aisle_zone,
        image_url=cat.image_url,
        product_count=0,
    )


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")

    if payload.name is not None:
        cat.name = payload.name.strip()
        cat.slug = _slugify(cat.name)
    if payload.description is not None:
        cat.description = payload.description
    if payload.aisle_zone is not None:
        cat.aisle_zone = payload.aisle_zone
    if payload.image_url is not None:
        cat.image_url = payload.image_url

    db.commit()
    db.refresh(cat)
    count = (
        db.query(func.count(Product.id))
        .filter(Product.category_id == cat.id, Product.is_active == True)
        .scalar()
        or 0
    )
    return CategoryResponse(
        id=cat.id,
        name=cat.name,
        slug=cat.slug,
        description=cat.description,
        aisle_zone=cat.aisle_zone,
        image_url=cat.image_url,
        product_count=int(count),
    )


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")
    if db.query(Product).filter(Product.category_id == category_id).count() > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete category while products belong to it.",
        )
    db.delete(cat)
    db.commit()
