"""Product recommendations (Apriori Market Basket Analysis) routes."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_engine.recommendations.apriori_engine import run_apriori_mining

from ..auth import require_admin
from ..database import get_db
from ..models import Product, Recommendation, User
from ..schemas import RecommendationOut
from ..services.offer_service import (
    compute_discounted_price,
    get_active_offers_map,
    get_best_offer_for_product,
)

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])


@router.get("/product/{product_id}", response_model=List[RecommendationOut])
def get_product_recommendations(
    product_id: int,
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
):
    by_product, by_category = get_active_offers_map(db)
    rows = (
        db.query(Recommendation)
        .options(
            joinedload(Recommendation.recommended_product).joinedload(Product.category),
            joinedload(Recommendation.recommended_product).joinedload(Product.inventory),
        )
        .filter(Recommendation.product_id == product_id)
        .order_by(desc(Recommendation.lift), desc(Recommendation.confidence))
        .limit(limit)
        .all()
    )
    output: List[RecommendationOut] = []
    for r in rows:
        rp = r.recommended_product
        if not rp or not rp.is_active:
            continue
        base = float(rp.price)
        offer = get_best_offer_for_product(rp, by_product, by_category)
        disc, _ = compute_discounted_price(base, offer)
        avail = int(rp.inventory.available_quantity) if rp.inventory else 0
        output.append(
            RecommendationOut(
                product_id=rp.id,
                sku=rp.sku,
                name=rp.name,
                brand=rp.brand,
                category_name=rp.category.name if rp.category else "",
                price=round(base, 2),
                discounted_price=disc,
                available_quantity=avail,
                image_url=rp.image_url,
                aisle_location=rp.aisle_location,
                support=float(r.support),
                confidence=float(r.confidence),
                lift=float(r.lift),
                rule_source=r.rule_source,
                data_source=r.data_source,
            )
        )
    return output


@router.get("/rules")
def list_apriori_rules(
    data_source: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Recommendation)
        .options(
            joinedload(Recommendation.product),
            joinedload(Recommendation.recommended_product),
        )
        .order_by(desc(Recommendation.lift), desc(Recommendation.confidence))
    )
    if data_source in ("demo", "real"):
        q = q.filter(Recommendation.data_source == data_source)
    rows = q.limit(limit).all()
    return [
        {
            "id": r.id,
            "antecedent_id": r.product_id,
            "antecedent_name": r.product.name if r.product else "",
            "antecedent_sku": r.product.sku if r.product else "",
            "consequent_id": r.recommended_product_id,
            "consequent_name": r.recommended_product.name if r.recommended_product else "",
            "consequent_sku": r.recommended_product.sku if r.recommended_product else "",
            "support": float(r.support),
            "confidence": float(r.confidence),
            "lift": float(r.lift),
            "rule_source": r.rule_source,
            "data_source": r.data_source,
        }
        for r in rows
    ]


@router.post("/recompute")
def recompute_apriori(
    min_support: float = Query(default=0.015, gt=0.0, le=0.5),
    min_confidence: float = Query(default=0.25, gt=0.0, le=1.0),
    min_lift: float = Query(default=1.15, ge=1.0, le=20.0),
    data_source: str = Query(default="demo"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return run_apriori_mining(
        db,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        data_source=data_source,
    )
