# Development & Verification Checklist

Project: **AI Powered Supermarket Intelligence Assistant**  
Reference Specification: User Requirements + Attached Academic PPT (`Department of CSE / AAACET`)

## Phase 1: Workspace, Architecture & Requirements Analysis
- [x] Inspect workspace and analyze attached academic PPT requirements
- [x] Identify technical risks & external requirements (MySQL host, LLM API key separation, demo vs real data separation, image assets)
- [x] Create folder structure, `.gitignore`, `.env.example`, and `backend/requirements.txt`
- [x] Setup isolated Python virtual environment and install dependencies (`xgboost`, `mlxtend`, `pymysql`, `bcrypt`, `faiss-cpu`, `slowapi`, `langchain*`, `playwright`)
- [x] Initialize React + Vite frontend (`react`, `react-router-dom`, `recharts`, `axios`)

## Phase 2: Database Design & Dataset Generation
- [x] Write normalized MySQL 8.0 DDL (`database/schema.sql`) with 16 tables, FKs, indexes, unique constraints, timestamps
- [x] Build dataset generator (`database/generate_demo_dataset.py`) with 115 realistic products, 125 batches, 17 offers, and 150 days (2,434 transactions) of basket data + 115 local SVG product images
- [x] Separate `datasets/demo/` and `datasets/real_data/` (CSV templates + demo CSVs + `data_source` isolation)
- [x] Generate `database/sample_data.sql` and `database/init_db.py`

## Phase 3: FastAPI Backend & Security
- [x] Configuration (`config.py`) & Database layer (`database.py`) supporting MySQL (`mysql+pymysql://`) + local SQLite WAL mode
- [x] SQLAlchemy ORM models (`models.py`) aligned with `schema.sql`
- [x] JWT + bcrypt auth & RBAC (`auth/security.py`, `auth/dependencies.py`)
- [x] Services & Routes: Auth, Categories, Products (+ image upload validation), Inventory, Batches (FEFO & expired exclusion), Offers (auto-deactivation), Cart, Sales, Alerts (deduplicated + resolution), CSV Imports (`data_source='real'`), Analytics, Admin Users
- [x] Rate limiting (`slowapi`), CORS, upload validation, audit logging

## Phase 4: AI Chatbot (SQL + RAG + Anti-Hallucination)
- [x] Curated supermarket knowledge base (`ai_engine/knowledge_base/*.md`)
- [x] Intent classifier & entity extractor (`intent_classifier.py`)
- [x] Parameterized SQL retriever (`sql_retriever.py`) — zero dynamic raw SQL
- [x] FAISS + TF-IDF hybrid RAG retriever (`rag_retriever.py`)
- [x] Configurable LLM client (`groq`, `openai`, `anthropic`, `demo` fallback)
- [x] Response validator (`response_validator.py`) enforcing strict factual grounding
- [x] Conversational session context memory (`assistant.py`)

## Phase 5: ML Demand Forecasting & Apriori Recommendations
- [x] Forecasting preprocessing (`ml_engine/forecasting/preprocess.py`) — daily aggregation, lag/rolling/calendar features, chronological split
- [x] Model training & evaluation (`train.py`) — Ridge Baseline vs XGBoost, real RMSE / MAE / zero-safe MAPE
- [x] Prediction & saved models (`predict.py`, `saved_models/`) with `is_experimental` flag for low-history items
- [x] Apriori market basket engine (`ai_engine/recommendations/apriori_engine.py`) with real support, confidence, lift (78 rules mined)

## Phase 6: React Frontend (Customer & Admin)
- [x] Responsive layout, routing, AuthContext, CartContext, Axios API client
- [x] Customer pages: Home, Catalog, Product Detail (with Apriori recommendations), AI Assistant page + chat drawer, Cart, Login/Register/Profile
- [x] Admin pages: Protected Dashboard Overview, Products & Categories, Inventory & Stock History, Expiry & Batches, Offers, Sales & Analytics, AI/ML & Alerts, CSV Imports, User Management

## Phase 7: Testing, QA & Verification
- [x] Backend unit & integration tests (`pytest`): **15/15 passed**
- [x] Production frontend build (`npm run build`): **Succeeded (532 modules)**
- [x] Live Chrome Playwright E2E QA across all customer + admin pages and `390x844` mobile layout: **Passed (0 console errors, 0 5xx)**

## Phase 8: Deployment & Final Documentation
- [x] Prepare GitHub repository, Docker Compose, `render.yaml`, `frontend/vercel.json`, `backend/Dockerfile`
- [x] Complete `README.md` & `docs/*.md` (`ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `AI_ML_METHODOLOGY.md`, `API_REFERENCE.md`, `TESTING_REPORT.md`, `DEPLOYMENT_GUIDE.md`, `PROJECT_REPORT.md`)
- [ ] External live cloud deployment (requires user sign-in/credentials for TiDB Cloud MySQL, Render, and Vercel)
