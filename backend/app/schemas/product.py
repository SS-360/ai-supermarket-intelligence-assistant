"""Product and category schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    slug: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    aisle_zone: Optional[str] = Field(default=None, max_length=50)
    image_url: Optional[str] = Field(default=None, max_length=500)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = None
    aisle_zone: Optional[str] = Field(default=None, max_length=50)
    image_url: Optional[str] = Field(default=None, max_length=500)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: Optional[str] = None
    aisle_zone: Optional[str] = None
    image_url: Optional[str] = None
    product_count: int = 0


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2, max_length=180)
    brand: str = Field(..., min_length=1, max_length=100)
    category_id: int = Field(..., gt=0)
    description: Optional[str] = None
    unit: str = Field(default="1 unit", max_length=50)
    price: float = Field(..., gt=0)
    aisle_location: str = Field(..., min_length=2, max_length=60)
    image_url: Optional[str] = Field(default=None, max_length=500)
    is_featured: bool = False
    is_active: bool = True
    reorder_level: int = Field(default=15, ge=0)
    initial_stock: int = Field(default=0, ge=0)
    initial_batch_number: Optional[str] = Field(default=None, max_length=80)
    initial_expiry_date: Optional[str] = None
    data_source: Literal["demo", "real"] = "real"


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    brand: Optional[str] = Field(default=None, min_length=1, max_length=100)
    category_id: Optional[int] = Field(default=None, gt=0)
    description: Optional[str] = None
    unit: Optional[str] = Field(default=None, max_length=50)
    price: Optional[float] = Field(default=None, gt=0)
    aisle_location: Optional[str] = Field(default=None, min_length=2, max_length=60)
    image_url: Optional[str] = Field(default=None, max_length=500)
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None
    reorder_level: Optional[int] = Field(default=None, ge=0)


class ActiveOfferSummary(BaseModel):
    id: int
    title: str
    discount_type: str
    discount_value: float
    end_date: datetime


class ProductResponse(BaseModel):
    id: int
    sku: str
    name: str
    brand: str
    category_id: int
    category_name: str
    description: Optional[str] = None
    unit: str
    price: float
    discounted_price: float
    discount_badge: Optional[str] = None
    active_offer: Optional[ActiveOfferSummary] = None
    aisle_location: str
    image_url: Optional[str] = None
    is_featured: bool
    is_active: bool
    popularity_score: int
    available_quantity: int
    reorder_level: int
    in_stock: bool
    is_low_stock: bool
    data_source: str
    created_at: datetime


class ProductListResponse(BaseModel):
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int
    brands: List[str] = []
