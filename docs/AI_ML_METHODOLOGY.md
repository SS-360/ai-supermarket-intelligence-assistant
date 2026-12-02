# AI Chatbot, Demand Forecasting & Apriori Methodology

## 1. AI Shopping Assistant (Hybrid SQL + RAG + Anti-Hallucination)

### Pipeline Stages
1. **Intent Classification & Entity Extraction** (`ai_engine/chatbot/intent_classifier.py`):
   - Identifies intents: `price_query`, `stock_query`, `budget_filter` (e.g., *under Rs.100*), `offers_query`, `recommendation_query`, `category_query`, `aisle_query`, `policy_faq`, `product_search`, and `greeting`.
   - Resolves multi-turn conversational context using recent `chat_logs` per `session_id`.
2. **Parameterized SQL Retrieval** (`ai_engine/chatbot/sql_retriever.py`):
   - Executes strictly parameterized SQLAlchemy queries against live `products`, `inventory`, `categories`, `offers`, and `recommendations` tables.
   - Zero raw dynamic SQL strings are accepted or executed from user input (mitigating SQL injection).
3. **RAG Retrieval** (`ai_engine/chatbot/rag_retriever.py`):
   - Indexes markdown policy & store guide documents (`store_policies.md`, `faqs.md`, `store_guide.md`) using TF-IDF n-gram vectors normalized into a **FAISS `IndexFlatIP`** cosine similarity index.
4. **LLM Generation / Demo Fallback** (`ai_engine/chatbot/llm_client.py`):
   - Configurable via `LLM_PROVIDER` (`groq`, `openai`, `anthropic`, or `demo`).
   - When an API key is absent or `LLM_PROVIDER=demo`, operates transparently in `demo_fallback` deterministic mode without mimicking an external LLM.
5. **Post-Generation Anti-Hallucination Validator** (`ai_engine/chatbot/response_validator.py`):
   - Cross-checks currency numbers (`Rs. ...`) and stock unit claims in generated text against retrieved SQL records and RAG excerpts. Any ungrounded claim fails validation and falls back to the verified deterministic formatter.

---

## 2. Machine Learning — Demand Forecasting (`ml_engine/forecasting/`)

1. **Daily Aggregation & Gap Filling** (`preprocess.py`):
   - Aggregates `sale_items` by calendar date (`ds`) per SKU and fills zero-sale days across the store timeline.
2. **Leakage-Free Feature Engineering**:
   - Calendar: `day_of_week`, `is_weekend`, `day_of_month`, `is_payday`, `month`, `day_idx`.
   - Lag & Rolling (shifted by 1 day before rolling): `lag_1`, `lag_7`, `lag_14`, `rolling_mean_7`, `rolling_mean_14`, `rolling_std_7`.
3. **Strict Chronological Validation Split**:
   - The most recent 20% (minimum 7 days) is held out chronologically—never randomly shuffled—so evaluation reflects real forward forecasting accuracy.
4. **Model Comparison & Selection** (`train.py`):
   - Trains both a regularized linear baseline (**Ridge Regression**) and **XGBoost Regressor** (`XGBRegressor`), selecting the lowest holdout `RMSE` model per product.
   - Computes `RMSE`, `MAE`, and zero-safe `MAPE` (computed strictly over days with `actual > 0` to avoid division-by-zero distortion).
   - Products with `< 30` history days or `< 10` non-zero sales days are flagged `is_experimental = True` and use an honest moving-average baseline.

---

## 3. Product Recommendations — Apriori (`ai_engine/recommendations/apriori_engine.py`)

- Converts historical multi-item receipts into a one-hot basket matrix via `mlxtend.preprocessing.TransactionEncoder`.
- Extracts frequent itemsets via `apriori(..., min_support=0.015, max_len=2)` and computes pairwise rules via `association_rules(..., metric="confidence", min_threshold=0.25)` filtered by `lift >= 1.15`.
- Persists genuine rules (`support`, `confidence`, `lift`) into the `recommendations` table and surfaces them on customer Product Detail pages and AI Assistant pairing queries.
