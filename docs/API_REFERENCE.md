# REST API Reference

Interactive Swagger / OpenAPI documentation is served automatically by FastAPI at `/docs` and ReDoc at `/redoc`.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a new customer account (returns JWT + user profile).
- `POST /api/auth/login` — Authenticate customer or admin (returns JWT).
- `GET /api/auth/me` — Fetch current user profile (Auth required).
- `PUT /api/auth/me` — Update profile name, phone, address, or password (Auth required).

## Catalog & Categories (`/api/products`, `/api/categories`)
- `GET /api/categories` — List all categories with active product counts.
- `GET /api/products` — Search, filter (`q`, `category_id`, `brand`, `min_price`, `max_price`, `in_stock_only`, `on_offer_only`, `data_source`), sort (`popularity`, `price_asc`, `price_desc`, `name`), and paginate products.
- `GET /api/products/{id}` — Retrieve full product details, active offers, and non-expired stock.
- `POST /api/products` *(Admin)* — Create a product and optional initial batch.
- `PUT /api/products/{id}` *(Admin)* — Update product details or pricing.
- `DELETE /api/products/{id}` *(Admin)* — Delete or safely deactivate product.
- `POST /api/products/{id}/image` *(Admin)* — Upload validated product image (`.png/.jpg/.jpeg/.webp/.svg`, max 5 MB).

## Inventory & Expiry Batches (`/api/inventory`, `/api/batches`)
- `GET /api/inventory` *(Admin)* — List inventory stock levels and low-stock indicators.
- `PUT /api/inventory/{product_id}` *(Admin)* — Update stock quantity or reorder level.
- `GET /api/inventory/movements` *(Admin)* — Audit trail of all stock movements.
- `GET /api/batches` *(Admin)* — List batches (`all`, `expired`, `expiring_soon`, `healthy`).
- `POST /api/batches` *(Admin)* — Receive new batch with expiry date.
- `POST /api/batches/{id}/writeoff` *(Admin)* — Write off expired batch units.

## Offers, Cart, Sales & Alerts
- `GET /api/offers` — List currently active valid offers (auto-deactivates expired offers).
- `POST /api/offers`, `PUT /api/offers/{id}`, `DELETE /api/offers/{id}` *(Admin)* — Manage offers.
- `GET /api/cart`, `POST /api/cart`, `PUT /api/cart/{product_id}`, `DELETE /api/cart/{product_id}` *(Customer/Auth)* — Persistent cart with live offer calculation.
- `POST /api/sales` *(Auth)* — Record admin POS sale or customer store pickup reservation with FEFO batch deduction.
- `GET /api/sales` *(Admin)* / `GET /api/sales/my` *(Customer)* — View sales history.
- `GET /api/alerts` *(Admin)*, `POST /api/alerts/sync` *(Admin)*, `POST /api/alerts/{id}/resolve` *(Admin)* — Low-stock and expiry alerts.

## AI Chatbot, ML Forecasts, Recommendations & Imports
- `POST /api/chatbot/ask` — Query AI Shopping Assistant (`{ message, session_id }`).
- `GET /api/chatbot/status` — Check active LLM mode and RAG chunk count.
- `GET /api/recommendations/product/{product_id}` — Fetch Apriori frequently bought-together products.
- `GET /api/recommendations/rules` *(Admin)* / `POST /api/recommendations/recompute` *(Admin)* — View/recompute Apriori rules.
- `GET /api/forecasts/{product_id}` *(Admin)* / `POST /api/forecasts/train` *(Admin)* — View/train demand forecasts and accuracy metrics.
- `GET /api/analytics/overview` *(Admin)* / `GET /api/analytics/sales` *(Admin)* — KPIs and daily/weekly/monthly sales charts.
- `POST /api/imports/products` *(Admin)* / `POST /api/imports/sales` *(Admin)* / `GET /api/imports/logs` *(Admin)* — Validated CSV real-data imports.
- `GET /api/admin/users` *(Admin)* / `PUT /api/admin/users/{id}` *(Admin)* — Manage user accounts.
