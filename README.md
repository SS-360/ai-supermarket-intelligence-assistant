# AI Powered Supermarket Intelligence Assistant

A full-stack, production-structured web application combining **Live Retail Catalog & FEFO Inventory Control**, an **Anti-Hallucination RAG + SQL AI Shopping Assistant**, **XGBoost Demand Forecasting**, **Apriori Market Basket Recommendations**, and an **Admin Store Intelligence Portal**.

---

## Key Features

### Customer Storefront
- **Home & Catalog Browsing**: Search by name/brand/SKU, filter by category, brand, price ceiling, in-stock availability, and active offers, and sort by popularity or price.
- **Product Details & Basket Pairings**: Displays live non-expired stock quantity, aisle location, active offer pricing, and **Frequently Bought Together** items discovered by Apriori association rule mining.
- **AI Shopping Assistant**: Natural-language Q&A backed strictly by parameterized SQLAlchemy queries and a FAISS + TF-IDF policy/FAQ RAG retriever with post-generation validation to prevent fabricated prices or stock counts.
- **Customer Authentication & Cart**: Registration, login, profile updates, persistent shopping cart with live discount calculation, and store pickup basket reservation (no fake online card gateway).

### Admin / Store Manager Portal
- **Dashboard Overview**: Real-time KPIs, 30-day revenue area chart, active alert resolution, recent transactions, and explicit **Demo vs. Real Data** separation indicators.
- **Product & Image Management**: Full CRUD, category manager, and validated image uploads.
- **Inventory & Batch Expiry (FEFO)**: Reorder thresholds, stock movement audit trail, batch-level expiry tracking, automatic exclusion of expired batches from sellable stock, and expired batch write-offs.
- **Offers & Sales Analytics**: Automatic deactivation of expired offers, POS billing entry, and daily/weekly/monthly revenue & category charts (`Recharts`).
- **AI & ML Operations**: Per-product demand forecasting (XGBoost vs. Ridge chronological split, RMSE/MAE/zero-safe MAPE, experimental flag for low-history SKUs) and Apriori rule mining controls.
- **CSV Data Import**: Validated product & sales CSV import pipelines tagging genuine store records as `data_source='real'`.

---

## Project Structure

```text
supermarket-intelligence-assistant/
├── ai_engine/
│   ├── chatbot/            # Intent classifier, SQL templates, FAISS RAG, LLM client, validator
│   ├── knowledge_base/     # Store policies, FAQs, and aisle floor plan markdown docs
│   └── recommendations/    # mlxtend Apriori market basket engine
├── backend/
│   ├── app/
│   │   ├── auth/           # bcrypt password hashing, JWT, RBAC dependencies
│   │   ├── models/         # 16 normalized SQLAlchemy ORM models
│   │   ├── routes/         # FastAPI REST endpoints
│   │   ├── schemas/        # Pydantic v2 request/response validation schemas
│   │   └── services/       # FEFO inventory, alerts, offers, sales, CSV imports, analytics
│   ├── tests/              # 15 pytest unit & integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── database/
│   ├── schema.sql          # MySQL 8.0+ DDL (16 tables, FKs, indexes, unique constraints)
│   ├── generate_demo_dataset.py
│   ├── sample_data.sql
│   └── init_db.py
├── datasets/
│   ├── demo/               # Synthetic demo dataset (115 products, 125 batches, 2,434 sales)
│   └── real_data/          # Real store CSV templates
├── docs/                   # Architecture, ER diagram, AI/ML methodology, API, testing, deployment
├── frontend/
│   ├── public/images/products/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/customer/
│   │   ├── pages/admin/
│   │   └── services/
│   ├── vercel.json
│   └── package.json
├── ml_engine/
│   ├── forecasting/        # Preprocessing, XGBoost/Ridge training, chronological eval, CLI
│   └── saved_models/       # Serialized .joblib models
├── docker-compose.yml
├── render.yaml
└── .env.example
```

---

## Local Setup Instructions

### 1. Configure Environment
Copy `.env.example` to `.env` and update values as needed:
```bash
cp .env.example .env
```
- For **MySQL**: set `DATABASE_URL=mysql+pymysql://<user>:<password>@<host>:3306/supermarket_db?charset=utf8mb4`
- For quick **local development without a running MySQL server**, omit `DATABASE_URL` or use `sqlite:///./supermarket_local.db`.
- For **Live LLM** (optional): set `LLM_PROVIDER=groq` (or `openai` / `anthropic`) and `LLM_API_KEY=<your_key>`. Otherwise `LLM_PROVIDER=demo` runs the verified deterministic grounded mode.

### 2. Backend & Database Initialization
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r backend/requirements.txt

# Initialize schema, seed 115 demo products + 2,434 sales, mine Apriori rules, and train top ML models
python database/init_db.py --with-demo --train-ml

# Run FastAPI backend
uvicorn backend.app.main:app --reload --port 8000
```
Swagger API Docs: `http://localhost:8000/docs`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 4. Running Automated Tests
```bash
cd backend
pytest -v
```

---

## Demo Testing Credentials (Development Seed)
When initialized locally with `database/init_db.py --with-demo`:
- **Admin Login**: `admin@freshmart.app` / `Admin@FreshMart2026` *(override via `DEFAULT_ADMIN_EMAIL` and `DEFAULT_ADMIN_PASSWORD` in `.env` before deploying to production)*
- **Demo Customer Login**: `customer@freshmart.app` / `Customer@123` *(or register any new customer account via `/register`)*

---

## Documentation Index
- [Project Report](docs/PROJECT_REPORT.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Design & ER Diagram](docs/DATABASE_DESIGN.md)
- [AI & ML Methodology](docs/AI_ML_METHODOLOGY.md)
- [REST API Reference](docs/API_REFERENCE.md)
- [Testing & QA Report](docs/TESTING_REPORT.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
