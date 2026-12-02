# Production Deployment Guide

This project is pre-configured for zero-cost or free-tier cloud deployment across managed MySQL, FastAPI backend, and React Vite frontend.

## Verified Hosting Compatibility (2026)
- **Managed MySQL Database**: **TiDB Cloud Starter / Serverless** (MySQL 8.0/5.7 protocol compatible, 25 GiB free row storage, 250M RUs/month, TLS enabled, no credit card required). *Note: Aiven retired its MySQL Free Tier on November 6, 2026.*
- **Backend API**: **Render Web Service** (Free tier: 750 hours/month, Python runtime via [`render.yaml`](file:///d:/hari%20website/render.yaml), automatic `/api/health` checks; or portable Docker deployment via [`backend/Dockerfile`](file:///d:/hari%20website/backend/Dockerfile)).
- **Frontend SPA**: **Vercel Hobby** (Free tier for Vite + React with SPA routing configured in [`frontend/vercel.json`](file:///d:/hari%20website/frontend/vercel.json)).

---

## Step 1: Provision Managed MySQL (TiDB Cloud Starter)
1. Create a free Starter cluster in [TiDB Cloud](https://tidbcloud.com/).
2. Create database `supermarket_db` and obtain the MySQL connection parameters (`HOST`, `PORT` 4000, `USER`, `PASSWORD`).
3. Import schema and optional demo dataset:
   ```bash
   mysql -h <TIDB_HOST> -P 4000 -u <USER> -p --ssl-mode=VERIFY_IDENTITY supermarket_db < database/schema.sql
   ```
   Or via Python initialization:
   ```bash
   DATABASE_URL="mysql+pymysql://<USER>:<PASSWORD>@<HOST>:4000/supermarket_db?charset=utf8mb4" \
   DEFAULT_ADMIN_EMAIL="admin@freshmart.app" \
   DEFAULT_ADMIN_PASSWORD="<STRONG_PASSWORD>" \
   python database/init_db.py --with-demo --train-ml
   ```

## Step 2: Deploy FastAPI Backend (Render)
1. Push this repository to GitHub.
2. In Render, select **New -> Blueprint** and point to [`render.yaml`](file:///d:/hari%20website/render.yaml).
3. Configure required secret environment variables in Render Dashboard:
   - `DATABASE_URL` = `mysql+pymysql://<USER>:<PASSWORD>@<HOST>:4000/supermarket_db?charset=utf8mb4`
   - `JWT_SECRET_KEY` = auto-generated strong random secret
   - `CORS_ORIGINS` = `https://<YOUR_VERCEL_DOMAIN>.vercel.app`
   - `LLM_PROVIDER` = `groq` (or `openai`, `anthropic`, or `demo`)
   - `LLM_API_KEY` = your provider API key (leave empty if using `demo`)
   - `DEFAULT_ADMIN_EMAIL` & `DEFAULT_ADMIN_PASSWORD`
4. Verify live health endpoint: `https://<YOUR_RENDER_APP>.onrender.com/api/health`.

## Step 3: Deploy React Frontend (Vercel)
1. Import the repository into Vercel with **Root Directory** set to `frontend`.
2. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://<YOUR_RENDER_APP>.onrender.com/api`
3. Deploy (`npm run build` -> `dist/`). [`frontend/vercel.json`](file:///d:/hari%20website/frontend/vercel.json) handles React Router deep links.

## Step 4: Local Full-Stack Docker Deployment
For local MySQL 8.0 + FastAPI execution using Docker:
```bash
docker compose up --build -d
docker compose exec backend python database/init_db.py --with-demo --train-ml
```
