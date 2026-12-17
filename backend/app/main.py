"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.routers import admin, auth, health, inventory, medicines, ml, pharmacies, reservations, search

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description=(
        "MediWare — Intelligent Medicine Availability and Shortage Prediction Platform. "
        "Note: MediWare provides availability and ML risk indicators only; never medical advice."
    ),
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_V1_PREFIX
app.include_router(health.router, prefix=prefix)
app.include_router(auth.router, prefix=prefix)
app.include_router(pharmacies.router, prefix=prefix)
app.include_router(medicines.router, prefix=prefix)
app.include_router(search.router, prefix=prefix)
app.include_router(inventory.router, prefix=prefix)
app.include_router(reservations.router, prefix=prefix)
app.include_router(ml.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)
