"""Normalized SQLAlchemy ORM models aligned with database/schema.sql."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base

# Use Integer on SQLite autoincrement compatibility while keeping BigInteger semantics on MySQL
PKType = BigInteger().with_variant(Integer, "sqlite")


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(190), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum("customer", "admin", name="user_role_enum"),
        nullable=False,
        default="customer",
    )
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    cart_items: Mapped[list["CartItem"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Category(Base, TimestampMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    aisle_zone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base, TimestampMixin):
    __tablename__ = "products"
    __table_args__ = (
        Index("idx_products_name", "name"),
        Index("idx_products_brand", "brand"),
        Index("idx_products_category", "category_id"),
        Index("idx_products_price", "price"),
        Index("idx_products_source", "data_source"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    category_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("categories.id", onupdate="CASCADE", ondelete="RESTRICT"), nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    unit: Mapped[str] = mapped_column(String(50), nullable=False, default="1 unit")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    aisle_location: Mapped[str] = mapped_column(String(60), nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    popularity_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="product_source_enum"), nullable=False, default="real"
    )

    category: Mapped["Category"] = relationship(back_populates="products")
    inventory: Mapped[Optional["Inventory"]] = relationship(
        back_populates="product", uselist=False, cascade="all, delete-orphan"
    )
    batches: Mapped[list["ProductBatch"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    offers: Mapped[list["Offer"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class Inventory(Base, TimestampMixin):
    __tablename__ = "inventory"
    __table_args__ = (Index("idx_inventory_low_stock", "available_quantity", "reorder_level"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False, unique=True
    )
    available_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reserved_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reorder_level: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    max_stock_level: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    last_restocked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    product: Mapped["Product"] = relationship(back_populates="inventory")


class ProductBatch(Base, TimestampMixin):
    __tablename__ = "product_batches"
    __table_args__ = (
        UniqueConstraint("product_id", "batch_number", name="uq_product_batch"),
        Index("idx_batches_expiry", "expiry_date", "is_expired"),
        Index("idx_batches_product_qty", "product_id", "is_expired", "quantity"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    initial_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cost_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    manufactured_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_expired: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="batch_source_enum"), nullable=False, default="real"
    )

    product: Mapped["Product"] = relationship(back_populates="batches")


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (Index("idx_movements_product_date", "product_id", "created_at"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    batch_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("product_batches.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    movement_type: Mapped[str] = mapped_column(
        Enum("restock", "sale", "adjustment", "expired_writeoff", "import", name="movement_type_enum"),
        nullable=False,
    )
    quantity_change: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    performed_by: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class Offer(Base, TimestampMixin):
    __tablename__ = "offers"
    __table_args__ = (Index("idx_offers_active_dates", "is_active", "start_date", "end_date"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    product_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=True
    )
    category_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("categories.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=True
    )
    discount_type: Mapped[str] = mapped_column(
        Enum("percentage", "flat", name="discount_type_enum"), nullable=False, default="percentage"
    )
    discount_value: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    min_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="offer_source_enum"), nullable=False, default="real"
    )

    product: Mapped[Optional["Product"]] = relationship(back_populates="offers")
    category: Mapped[Optional["Category"]] = relationship()


class Sale(Base, TimestampMixin):
    __tablename__ = "sales"
    __table_args__ = (
        Index("idx_sales_date", "sale_date"),
        Index("idx_sales_source", "data_source"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    transaction_code: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    customer_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    channel: Mapped[str] = mapped_column(String(40), nullable=False, default="in_store_pos")
    total_items: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False, default="UPI")
    sale_date: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="sale_source_enum"), nullable=False, default="real"
    )

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale", cascade="all, delete-orphan"
    )


class SaleItem(Base):
    __tablename__ = "sale_items"
    __table_args__ = (
        Index("idx_sale_items_sale", "sale_id"),
        Index("idx_sale_items_product", "product_id"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    sale_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("sales.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="RESTRICT"), nullable=False
    )
    batch_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("product_batches.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    sale: Mapped["Sale"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()


class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"
    __table_args__ = (Index("idx_alerts_status_type", "status", "alert_type"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    batch_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("product_batches.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=True
    )
    alert_type: Mapped[str] = mapped_column(
        Enum("low_stock", "expiring_soon", "expired", name="alert_type_enum"), nullable=False
    )
    severity: Mapped[str] = mapped_column(
        Enum("info", "warning", "critical", name="alert_severity_enum"),
        nullable=False,
        default="warning",
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    current_value: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    threshold_value: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("active", "resolved", name="alert_status_enum"),
        nullable=False,
        default="active",
    )
    resolved_by: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="alert_source_enum"), nullable=False, default="real"
    )

    product: Mapped["Product"] = relationship()
    batch: Mapped[Optional["ProductBatch"]] = relationship()


class Forecast(Base, TimestampMixin):
    __tablename__ = "forecasts"
    __table_args__ = (
        UniqueConstraint("product_id", "forecast_date", "model_name", name="uq_forecast_product_date_model"),
        Index("idx_forecasts_date", "forecast_date"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False)
    predicted_quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    lower_bound: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    upper_bound: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    rmse: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    mae: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    mape: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    is_experimental: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="forecast_source_enum"), nullable=False, default="real"
    )
    generated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    product: Mapped["Product"] = relationship()


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"
    __table_args__ = (
        UniqueConstraint("product_id", "recommended_product_id", "data_source", name="uq_rec_pair"),
        Index("idx_rec_product_lift", "product_id", "lift"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    recommended_product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    support: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False)
    lift: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    rule_source: Mapped[str] = mapped_column(String(60), nullable=False, default="apriori")
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="rec_source_enum"), nullable=False, default="real"
    )

    product: Mapped["Product"] = relationship(foreign_keys=[product_id])
    recommended_product: Mapped["Product"] = relationship(foreign_keys=[recommended_product_id])


class CartItem(Base, TimestampMixin):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_cart_user_product"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("products.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    user: Mapped["User"] = relationship(back_populates="cart_items")
    product: Mapped["Product"] = relationship()


class ImportLog(Base):
    __tablename__ = "import_logs"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    import_type: Mapped[str] = mapped_column(
        Enum("products", "sales", name="import_type_enum"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    uploaded_by: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inserted_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_duplicates: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    data_source: Mapped[str] = mapped_column(
        Enum("demo", "real", name="import_source_enum"), nullable=False, default="real"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("idx_audit_created", "created_at"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[Optional[int]] = mapped_column(PKType, nullable=True)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class ChatLog(Base):
    __tablename__ = "chat_logs"
    __table_args__ = (Index("idx_chat_session", "session_id", "created_at"),)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("users.id", onupdate="CASCADE", ondelete="SET NULL"), nullable=True
    )
    user_query: Mapped[str] = mapped_column(Text, nullable=False)
    detected_intent: Mapped[str] = mapped_column(String(60), nullable=False)
    retrieval_source: Mapped[str] = mapped_column(String(60), nullable=False)
    llm_mode: Mapped[str] = mapped_column(String(60), nullable=False)
    assistant_response: Mapped[str] = mapped_column(Text, nullable=False)
    validation_passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
