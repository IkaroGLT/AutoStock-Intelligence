
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.router import router as auth_router
from app.imports.router import router as imports_router
from app.webhooks.router import router as webhook_router
from app.alerts.router import router as alerts_router
from app.products.router import router as products_router
from app.stock.router import router as stock_router
from app.previsoes.router import router as previsoes_router


app = FastAPI(
    title="AutoStock Intelligence API",
    description="API de gerenciamento inteligente de estoque",
    version="0.1.0",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "AUTOSTOCK_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Webhook-Token",
        "Idempotency-Key",
    ],
)

app.include_router(auth_router)
app.include_router(imports_router)
app.include_router(webhook_router)
app.include_router(alerts_router)
app.include_router(products_router)
app.include_router(stock_router)
app.include_router(previsoes_router)


@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "ok",
        "service": "autostock-api",
        "version": "0.1.0",
    }
