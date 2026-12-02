# Database Design — MySQL Normalized Schema

The database schema is defined in [`database/schema.sql`](file:///d:/hari%20website/database/schema.sql) and mirrored in SQLAlchemy ORM models at [`backend/app/models/models.py`](file:///d:/hari%20website/backend/app/models/models.py).

## Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ cart_items : "maintains"
    users ||--o{ sales : "places"
    users ||--o{ inventory_movements : "performs"
    users ||--o{ alerts : "resolves"
    users ||--o{ audit_logs : "triggers"
    users ||--o{ import_logs : "uploads"
    users ||--o{ chat_logs : "initiates"

    categories ||--o{ products : "groups"
    categories ||--o{ offers : "scopes"

    products ||--|| inventory : "summarizes"
    products ||--o{ product_batches : "tracks_batches"
    products ||--o{ inventory_movements : "logs"
    products ||--o{ offers : "discounts"
    products ||--o{ sale_items : "sold_in"
    products ||--o{ alerts : "triggers"
    products ||--o{ forecasts : "predicts"
    products ||--o{ recommendations : "antecedent"
    products ||--o{ recommendations : "consequent"
    products ||--o{ cart_items : "added_to"

    product_batches ||--o{ sale_items : "deducted_from"
    product_batches ||--o{ alerts : "expires"
    product_batches ||--o{ inventory_movements : "references"

    sales ||--|{ sale_items : "contains"
```

## Table Inventory (16 Normalized Tables)
1. **`users`**: Customer and Admin accounts with bcrypt hashes, role enum (`customer`, `admin`), contact details, and unique `email`.
2. **`categories`**: Product departments (`name`, unique `slug`, `aisle_zone`).
3. **`products`**: Master SKU catalog (`sku` unique, `name`, `brand`, `price`, `aisle_location`, `data_source`).
4. **`inventory`**: 1:1 stock summary (`available_quantity` excluding expired batches, `reorder_level`, `max_stock_level`).
5. **`product_batches`**: Batch-level expiry dates, remaining quantities, and `is_expired` enforcement (`uq_product_batch`).
6. **`inventory_movements`**: Complete audit ledger of restocks, FEFO sales deductions, manual adjustments, CSV imports, and expired write-offs.
7. **`offers`**: Product-level or category-level percentage/flat discounts with `start_date`, `end_date`, and automatic expiration deactivation.
8. **`sales`**: Receipt headers (`transaction_code` unique, `subtotal`, `discount_amount`, `total_amount`, `sale_date`, `data_source`).
9. **`sale_items`**: Receipt line items referencing `sale_id`, `product_id`, and deducted `batch_id`.
10. **`alerts`**: Deduplicated active/resolved notifications for `low_stock`, `expiring_soon`, and `expired`.
11. **`forecasts`**: Daily ML demand predictions (`predicted_quantity`, `lower_bound`, `upper_bound`, `model_name`, `rmse`, `mae`, `mape`, `is_experimental`).
12. **`recommendations`**: Apriori association rules (`product_id` → `recommended_product_id`, `support`, `confidence`, `lift`).
13. **`cart_items`**: Persistent customer basket (`uq_cart_user_product`).
14. **`import_logs`**: Row-level audit report for CSV product and sales imports.
15. **`audit_logs`**: Security and operational action trace.
16. **`chat_logs`**: Conversational session history, intent, retrieval source, LLM mode, and validation status.
