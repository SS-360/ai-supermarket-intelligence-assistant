"""FastAPI application entry point for AI Powered Supermarket Intelligence Assistant."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .config import BACKEND_DIR, get_settings
from .database import Base, engine
from .rate_limit import limiter
from .routes import (
    admin_users,
    alerts,
    analytics,
    auth,
    batches,
    cart,
    categories,
    chatbot,
    forecasts,
    imports,
    inventory,
    offers,
    products,
    recommendations,
    sales,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    uploads_dir = BACKEND_DIR / "uploads" / "products"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Production REST API for FreshMart AI Supermarket Intelligence Platform: "
        "Product Catalog, FEFO Batch Inventory, Automated Low-Stock & Expiry Alerts, "
        "RAG + SQL Anti-Hallucination Chatbot, XGBoost Demand Forecasting, and Apriori Recommendations."
    ),
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

uploads_root = BACKEND_DIR / "uploads"
uploads_root.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_root)), name="uploads")

for router in (
    auth.router,
    categories.router,
    products.router,
    inventory.router,
    batches.router,
    offers.router,
    cart.router,
    sales.router,
    alerts.router,
    chatbot.router,
    forecasts.router,
    recommendations.router,
    analytics.router,
    imports.router,
    admin_users.router,
):
    app.include_router(router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }
