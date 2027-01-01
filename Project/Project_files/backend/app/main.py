"""FastAPI application entrypoint for Campus Network Management System."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.database.seed import seed_database
from app.database.session import SessionLocal, init_db
from app.monitoring.scheduler import scheduler

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_database(db)
    if settings.enable_background_monitor:
        scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Centralized API for managing campus network devices, department-wise VLANs, "
        "authorized ICMP/TCP connectivity monitoring, manually configured logical topology, "
        "rule-based health analytics, operational alerts, and CSV reports."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

register_exception_handlers(app)
app.include_router(api_router)


@app.get("/api/health", tags=["System"])
def health_check() -> dict:
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }
