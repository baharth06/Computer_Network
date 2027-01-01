"""API router registry."""
from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.devices import router as devices_router
from app.api.monitoring import router as monitoring_router
from app.api.operations import (
    alerts_router,
    analytics_router,
    dashboard_router,
    reports_router,
    settings_router,
)
from app.api.topology import router as topology_router
from app.api.vlans import router as vlans_router

api_router = APIRouter(prefix="/api")
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(devices_router)
api_router.include_router(vlans_router)
api_router.include_router(monitoring_router)
api_router.include_router(topology_router)
api_router.include_router(analytics_router)
api_router.include_router(alerts_router)
api_router.include_router(reports_router)
api_router.include_router(settings_router)
