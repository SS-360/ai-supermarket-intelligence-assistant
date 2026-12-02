"""Inventory and batch expiry schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class InventoryUpdateRequest(BaseModel):
    available_quantity: Optional[int] = Field(default=None, ge=0)
    reorder_level: Optional[int] = Field(default=None, ge=0)
    max_stock_level: Optional[int] = Field(default=None, ge=1)
    adjustment_delta: Optional[int] = None
    reference_note: Optional[str] = Field(default="Manual inventory adjustment", max_length=255)
    expiry_date_for_addition: Optional[date] = None


class BatchCreateRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    batch_number: str = Field(..., min_length=2, max_length=80)
    quantity: int = Field(..., gt=0)
    cost_price: Optional[float] = Field(default=None, ge=0)
    manufactured_date: Optional[date] = None
    expiry_date: date
    data_source: Literal["demo", "real"] = "real"


class BatchUpdateRequest(BaseModel):
    quantity: Optional[int] = Field(default=None, ge=0)
    expiry_date: Optional[date] = None
    is_expired: Optional[bool] = None


class BatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: Optional[str] = None
    sku: Optional[str] = None
    batch_number: str
    quantity: int
    initial_quantity: int
    cost_price: Optional[float] = None
    manufactured_date: Optional[date] = None
    expiry_date: date
    is_expired: bool
    days_to_expiry: int
    expiry_status: str
    data_source: str
    created_at: datetime


class InventoryMovementResponse(BaseModel):
    id: int
    product_id: int
    product_name: Optional[str] = None
    sku: Optional[str] = None
    batch_id: Optional[int] = None
    movement_type: str
    quantity_change: int
    quantity_after: int
    reference_note: Optional[str] = None
    performed_by_email: Optional[str] = None
    created_at: datetime
