"""Offer, Alert, Sale, Cart, Chatbot, and Analytics schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class OfferCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    description: Optional[str] = None
    product_id: Optional[int] = Field(default=None, gt=0)
    category_id: Optional[int] = Field(default=None, gt=0)
    discount_type: Literal["percentage", "flat"] = "percentage"
    discount_value: float = Field(..., gt=0)
    min_quantity: int = Field(default=1, ge=1)
    start_date: datetime
    end_date: datetime
    is_active: bool = True
    data_source: Literal["demo", "real"] = "real"


class OfferUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = None
    discount_type: Optional[Literal["percentage", "flat"]] = None
    discount_value: Optional[float] = Field(default=None, gt=0)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None


class OfferResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    product_id: Optional[int] = None
    product_name: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    discount_type: str
    discount_value: float
    min_quantity: int
    start_date: datetime
    end_date: datetime
    is_active: bool
    is_currently_valid: bool
    data_source: str


class CartAddRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1, le=99)


class CartUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=99)


class CartItemResponse(BaseModel):
    id: int
    product_id: int
    sku: str
    name: str
    brand: str
    unit: str
    image_url: Optional[str] = None
    aisle_location: str
    quantity: int
    available_quantity: int
    unit_price: float
    discounted_unit_price: float
    line_subtotal: float
    line_discount: float
    line_total: float


class CartResponse(BaseModel):
    items: List[CartItemResponse]
    total_items: int
    subtotal: float
    total_discount: float
    grand_total: float


class SaleItemInput(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=500)


class SaleCreateRequest(BaseModel):
    items: List[SaleItemInput] = Field(..., min_length=1)
    payment_method: str = Field(default="UPI", max_length=40)
    channel: str = Field(default="in_store_pos", max_length=40)
    data_source: Literal["demo", "real"] = "real"


class SaleItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    sku: str
    quantity: int
    unit_price: float
    discount_amount: float
    line_total: float


class SaleResponse(BaseModel):
    id: int
    transaction_code: str
    customer_id: Optional[int] = None
    channel: str
    total_items: int
    subtotal: float
    discount_amount: float
    total_amount: float
    payment_method: str
    sale_date: datetime
    data_source: str
    items: List[SaleItemResponse] = []


class AlertResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    sku: str
    batch_id: Optional[int] = None
    batch_number: Optional[str] = None
    alert_type: str
    severity: str
    message: str
    current_value: Optional[int] = None
    threshold_value: Optional[int] = None
    status: str
    resolved_at: Optional[datetime] = None
    data_source: str
    created_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)
    session_id: Optional[str] = Field(default=None, max_length=100)
    data_scope: Literal["all", "real", "demo"] = "all"


class ChatProductCard(BaseModel):
    id: int
    sku: str
    name: str
    brand: str
    category: str
    unit: str
    price: float
    discounted_price: float
    available_quantity: int
    in_stock: bool
    aisle_location: str
    offer_title: Optional[str] = None
    image_url: Optional[str] = None
    data_source: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    intent: str
    retrieval_source: str
    llm_mode: str
    validation_passed: bool
    products: List[ChatProductCard] = []
    recommendations: List[ChatProductCard] = []
    sources: List[str] = []


class ForecastTrainRequest(BaseModel):
    product_id: Optional[int] = Field(default=None, gt=0)
    horizon_days: int = Field(default=14, ge=1, le=30)
    data_source: Literal["all", "demo", "real"] = "all"


class RecommendationOut(BaseModel):
    product_id: int
    sku: str
    name: str
    brand: str
    category_name: str
    price: float
    discounted_price: float
    available_quantity: int
    image_url: Optional[str] = None
    aisle_location: str
    support: float
    confidence: float
    lift: float
    rule_source: str
    data_source: str


class ImportReportResponse(BaseModel):
    import_id: int
    import_type: str
    filename: str
    total_rows: int
    inserted_rows: int
    skipped_duplicates: int
    invalid_rows: int
    errors: List[str] = []
    data_source: str
    created_at: datetime
