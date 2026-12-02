# Testing & Verification Report

All test suites and end-to-end checks below were executed after final source code edits.

## 1. Backend, AI, ML & Integration Automated Tests (`pytest`)
- **Command**: `python -m pytest -v` (executed in `backend/`)
- **Result**: **15 passed, 0 failed** in `7.06s` (isolated SQLite test fixture database)

| Test Suite | Tests Verified | Status |
| :--- | :--- | :--- |
| `tests/test_auth.py` | Customer registration, duplicate email `409`, invalid login `401`, customer RBAC block (`403` on admin routes), admin access `200`, profile update | **PASSED (2/2)** |
| `tests/test_products_inventory_expiry.py` | Expired batch exclusion from sellable stock, automatic offer expiration, price filtering & sorting, FEFO earliest-expiry deduction, invalid file upload rejection (`400`) | **PASSED (4/4)** |
| `tests/test_alerts_and_imports.py` | Idempotent low-stock/expiring-soon/expired alert generation (no duplicates), alert resolution, CSV product & sales real-data import (`data_source='real'`), duplicate/invalid row counts | **PASSED (2/2)** |
| `tests/test_chatbot_ai.py` | Natural-language queries (Aavin milk price, rice availability, under Rs.100 filter, active offers, Apriori bread pairings, dairy category), RAG policy retrieval, unknown product refusal, SQL injection resistance, `validate_response` blocking fabricated Rs. prices | **PASSED (3/3)** |
| `tests/test_ml_and_apriori.py` | Daily aggregation, strict chronological train/test split, zero-safe MAPE computation, XGBoost/Ridge training, low-history `is_experimental=True` flag, `mlxtend` Apriori rule mining, empty real-data zero-rule guard | **PASSED (3/3)** |
| `tests/test_integration_flows.py` | End-to-end flow: Admin adds product → Customer searches → Admin lowers stock below reorder → Chatbot returns live updated stock & price → Low-stock alert generated | **PASSED (1/1)** |

## 2. Frontend Production Build (`Vite`)
- **Command**: `npm run build` (executed in `frontend/`)
- **Result**: **SUCCEEDED** in `3.50s` (`532 modules transformed`, generated `dist/index.html`, CSS, and JS bundles).

## 3. End-to-End Browser Verification (Chrome via Playwright)
Executed against live FastAPI (`127.0.0.1:8000`) + Vite (`127.0.0.1:5173`):
- Home Page categories, featured, offers, and product cards rendered.
- Catalog Search (`?q=Aavin`) returned matching items.
- Product Detail page rendered stock, aisle location, and *Frequently Bought Together* Apriori section.
- AI Shopping Assistant page answered `"What is the price of Aavin milk?"` with live `28.00` price.
- Customer registration created account and redirected to storefront; item added to cart and Order Summary verified.
- Admin login (`admin@freshmart.app`) redirected to `/admin` and rendered Overview KPIs.
- All 9 Admin routes navigated cleanly: Overview, Products & Categories, Inventory & Stock, Expiry & Batches, Offers & Discounts, Sales & Analytics, AI / ML & Alerts, CSV Data Import, User Management.
- Mobile viewport (`390x844`) verified with **0 horizontal overflow**.
- **Runtime Diagnostics**: `Console errors: 0 | Page errors: 0 | 5xx responses: 0`.

## 4. Demo Seeding, Apriori & ML Training Metrics
Executed via `python database/init_db.py --with-demo --train-ml`:
- Seeded **115 products**, **125 batches**, **17 offers**, **2,434 transactions**, **11,377 sale items** (`data_source='demo'`).
- Synced **20 active alerts** (low-stock, expiring-soon, and expired batches).
- Mined **78 Apriori association rules** across **84 frequent itemsets** from 2,434 baskets.
- Sample chronological backtest outputs (10 pre-trained SKUs):
  - `DAI-001` (Aavin Green Magic Milk): `xgboost_regressor` | RMSE=`2.8526`, MAE=`2.3529`
  - `BEV-009` (Bisleri Mineral Water): `xgboost_regressor` | RMSE=`1.4760`, MAE=`1.2450`, MAPE=`40.5747%`
  - `DAI-002` (Aavin Nice Toned Milk): `ridge_baseline` | RMSE=`1.0028`, MAE=`0.8658`, MAPE=`40.1907%`
  - `DAI-009` (Britannia Whole Wheat Bread): `xgboost_regressor` | RMSE=`2.6185`, MAE=`2.3154`
  - `SNK-002` (Britannia Marie Gold Biscuits): `xgboost_regressor` | RMSE=`2.0317`, MAE=`1.6515`
