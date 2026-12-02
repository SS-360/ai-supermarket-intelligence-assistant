# Project Report — AI Powered Supermarket Intelligence Assistant

## 1. Project Overview
The **AI Powered Supermarket Intelligence Assistant** is a full-stack retail analytics, inventory control, and conversational shopping platform built to bridge live supermarket operational data with Artificial Intelligence and Machine Learning.

## 2. Problem Definition
- **Customer Friction**: Shoppers spend excessive time locating products, checking aisle numbers, verifying current stock availability, and finding active promotions, often relying on busy store staff.
- **Delayed Managerial Insights**: Store managers frequently depend on manual spreadsheets or disconnected POS exports, causing delayed reactions to low stock, expiring perishable batches, and demand spikes.
- **Disconnected Retail Chatbots**: Conventional chatbots only answer static FAQs without verifying live store inventory, batch expiry, or real pricing—creating risk of hallucinated prices and unavailable product claims.

## 3. Objectives
1. Provide a conversational AI assistant combining **SQL structured retrieval** and **RAG document retrieval** with strict anti-hallucination verification.
2. Predict product-level daily demand using **XGBoost** and linear baseline regression evaluated chronologically via **RMSE, MAE, and zero-safe MAPE**.
3. Automatically detect **low-stock** and **batch-level expiry** risks while excluding expired stock from available inventory using **FEFO** (First-Expired-First-Out).
4. Discover **frequently bought-together** product pairings via **Apriori Market Basket Analysis** (`mlxtend`).
5. Deliver a clean, responsive React web application with separate Customer Storefront and Protected Admin Management Portal.

## 4. Proposed System & Module Descriptions
1. **Customer Web Storefront**: Home page with categories, featured/popular items, active offers; Catalog with search, category/brand/price filters, and sorting; Product Detail view with Apriori pairings; Persistent Cart & Store Pickup Basket; Profile & Orders.
2. **AI Shopping Assistant**: Multi-turn chat interface with intent detection, parameterized SQL templates, FAISS cosine RAG over store policies/FAQs, configurable LLM provider (`groq`/`openai`/`anthropic`/`demo`), and post-generation factual validator.
3. **Admin Dashboard & Analytics**: Real-time KPIs, daily/weekly/monthly revenue and category charts (`Recharts`), recent transactions, and explicit Demo vs. Real data separation.
4. **Inventory & Batch Expiry Control**: Stock level updates, reorder thresholds, stock movement audit trail, batch expiry tracking, and one-click expired batch write-offs.
5. **Offers & CSV Import Pipeline**: Time-bound product/category discounts with automatic expiration deactivation, plus validated CSV upload pipelines for genuine store products and sales logs.
6. **Demand Forecasting & Apriori Engine**: Automated training, model persistence (`.joblib`), backtest comparison charts, experimental flags for low-history items, and live association rule mining.

## 5. Technology Stack
- **Frontend**: React 18, Vite 6, React Router v6, Recharts, Axios, HTML5, CSS3.
- **Backend**: Python 3.10+, FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, bcrypt, SlowAPI.
- **Database**: MySQL 8.0+ (16 normalized tables with foreign keys, composite indexes, unique constraints, and timestamps).
- **AI & RAG**: Configurable LLM API (Groq / OpenAI / Anthropic / Demo Fallback), FAISS (`IndexFlatIP`), scikit-learn TF-IDF retriever, LangChain compatibility.
- **Machine Learning**: Pandas, NumPy, scikit-learn (Ridge Regression), XGBoost (`XGBRegressor`), `mlxtend` (`apriori`, `association_rules`), joblib.

## 6. Limitations & Future Enhancements
- **Limitations**:
  - Live LLM natural-language phrasing depends on providing an external API key (`LLM_API_KEY`); when unconfigured, the system defaults transparently to its deterministic grounded fallback mode.
  - Products with fewer than 30 days of historical sales or fewer than 10 active sales days are marked *experimental* rather than claiming unreliable ML accuracy.
  - Managed cloud deployment requires external provider credentials (TiDB Cloud, Render, Vercel).
- **Future Enhancements**:
  - Barcode/QR scanner integration at POS billing terminals.
  - Automated supplier purchase-order generation triggered directly from 14-day demand forecasts.
  - Multilingual voice-enabled customer assistant (Tamil & English speech-to-text).
