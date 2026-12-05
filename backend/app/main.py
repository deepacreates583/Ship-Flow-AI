from fastapi import FastAPI

from app.core.config import settings
from app.api.auth import router as auth_router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Intelligent Autonomous Email Management Platform",
    debug=settings.DEBUG,
)


app.include_router(
    auth_router,
    prefix="/api/v1",
)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to ShipFlow AI",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }
