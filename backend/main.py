from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler

import models  # noqa: F401  # register metadata
from api.v1.endpoints.health import health_payload
from api.v1.router import api_router
from core.config import settings
from core.rate_limit import limiter

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "AI-Powered Placement Readiness Analyzer API. Compatibility scores and the Placement Readiness Index "
        "are application-defined estimates, not employer ATS decisions or hiring probabilities."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["health"])
def root_health():
    return health_payload()
