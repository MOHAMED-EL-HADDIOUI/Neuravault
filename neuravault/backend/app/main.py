"""
Neuravault API - Main Application Entry Point

Security features enabled:
- CORS restriction to allowed origins only
- Security headers middleware
- Rate limiting
- Input validation
- SSRF protection
- Global exception handling
- Structured logging with correlation IDs
"""
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
import traceback

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.correlation import CorrelationIdMiddleware
from app.core.rate_limit import RateLimitMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.csrf import CSRFMiddleware
from app.core.request_limits import RequestSizeLimitMiddleware
from app.core.cost_tracking import CostTrackingMiddleware
from app.models.user import User
from app.api.v1.auth import AuthDeps
from app.api.v1 import (
    documents,
    search,
    chat,
    graph,
    tags,
    vaults,
    auth,
    contradictions,
    timeline,
    notifications,
    collaboration,
    annotations,
    team,
    subscriptions,
    gmail,
    webclip,
    two_factor,
    email_verification,
    tasks,
    metrics,
)
from app.api.v1.auth import get_current_user
from app.models.user import User
from app.core.database import get_db
from sqlalchemy.orm import Session
from datetime import datetime

# Configure structured logging
configure_logging()
logger = get_logger(__name__)

# Determine if we're in production
# Support multiple production environment names (case-insensitive)
PRODUCTION_ENVIRONMENTS = {"production", "prod", "live", "staging"}
DEV_ENVIRONMENTS = {"local", "development", "dev"}
is_production = settings.ENVIRONMENT.lower() in PRODUCTION_ENVIRONMENTS
enable_docs = settings.ENVIRONMENT.lower() in DEV_ENVIRONMENTS

# Parse allowed origins from environment variable
# Format: comma-separated list of origins
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in settings.ALLOWED_ORIGINS.split(",")
    if origin.strip()
]

# Log configured origins for debugging
logger.info(
    "cors_origins_configured",
    environment=settings.ENVIRONMENT,
    origins_count=len(ALLOWED_ORIGINS),
    is_production=is_production,
    docs_enabled=enable_docs
)


app = FastAPI(
    title="Neuravault API",
    description="AI-powered personal knowledge management platform",
    version="1.0.0",
    docs_url="/docs" if enable_docs else None,
    redoc_url="/redoc" if enable_docs else None,
    openapi_url="/openapi.json" if enable_docs else None,
)

# Security headers middleware (add first for best protection)
app.add_middleware(
    SecurityHeadersMiddleware,
    production=is_production,
)

# Correlation ID middleware (add early for request tracing)
app.add_middleware(CorrelationIdMiddleware)

# CSRF protection middleware (add after security headers, before rate limiting)
app.add_middleware(CSRFMiddleware)

# Request size limits (prevent DoS via large payloads)
app.add_middleware(RequestSizeLimitMiddleware)

# Cost tracking middleware (track AI API costs)
app.add_middleware(
    CostTrackingMiddleware,
    daily_limit_usd=100.0,
    user_limit_usd=10.0,
)

# Rate limiting middleware
app.add_middleware(RateLimitMiddleware)

# CORS with restricted settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(ALLOWED_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-CSRF-Token"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
    max_age=600,
)

# Include API routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(two_factor.router, prefix="/api/v1")
app.include_router(email_verification.router, prefix="/api/v1")
app.include_router(tasks.router, prefix="/api/v1")
app.include_router(vaults.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")
app.include_router(tags.router, prefix="/api/v1")
app.include_router(contradictions.router, prefix="/api/v1")
app.include_router(timeline.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")
app.include_router(collaboration.router, prefix="/api/v1")
app.include_router(annotations.router, prefix="/api/v1")
app.include_router(team.router, prefix="/api/v1")
app.include_router(subscriptions.router, prefix="/api/v1")
app.include_router(gmail.router, prefix="/api/v1")
app.include_router(webclip.router, prefix="/api/v1")
app.include_router(metrics.router)  # Metrics at root level for Prometheus


# Global exception handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions with appropriate status codes."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle validation errors."""
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler to prevent information leakage in production.

    In development: Returns full traceback for debugging
    In production: Returns generic error message only
    """
    # Log the full error with structured logging
    logger.error(
        "unhandled_exception",
        exception_type=type(exc).__name__,
        exception_message=str(exc),
        path=request.url.path,
        method=request.method,
        exc_info=True,
    )

    if settings.DEBUG:
        # In debug mode, return full traceback
        return JSONResponse(
            status_code=500,
            content={
                "detail": str(exc),
                "type": type(exc).__name__,
                "traceback": traceback.format_exc(),
            },
        )

    # In production, return generic error
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


@app.get("/")
def read_root():
    """Health check endpoint — minimal response to reduce service fingerprinting."""
    return {"status": "running"}


@app.get("/health")
def health_check():
    """
    Liveness probe - checks if the application is running.
    Used by load balancers to determine if the instance should receive traffic.
    """
    return {"status": "healthy"}


@app.get("/readiness")
def readiness_check():
    """
    Readiness probe - checks if the application can handle requests.
    Verifies all critical dependencies: database, Redis, Gemini API, Celery workers, S3.
    Returns 200 if ready, 503 if not ready.
    """
    from fastapi import Response
    from sqlalchemy import text
    import time

    checks = {
        "database": {"status": False, "latency_ms": None},
        "redis": {"status": False, "latency_ms": None},
        "gemini_api": {"status": False, "latency_ms": None},
        "celery_workers": {"status": False, "active_workers": 0},
        "s3_storage": {"status": False, "latency_ms": None},
    }

    # Check database connectivity with latency
    try:
        from app.core.database import engine
        start = time.time()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        latency = (time.time() - start) * 1000
        checks["database"] = {"status": True, "latency_ms": round(latency, 2)}
    except Exception as e:
        logger.error("database_readiness_check_failed", error=str(e))
        checks["database"] = {"status": False, "error": str(e)}

    # Check Redis connectivity with latency
    try:
        import redis
        r = redis.from_url(
            settings.REDIS_URL,
            password=settings.REDIS_PASSWORD or None,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        start = time.time()
        r.ping()
        latency = (time.time() - start) * 1000
        checks["redis"] = {"status": True, "latency_ms": round(latency, 2)}
    except Exception as e:
        logger.error("redis_readiness_check_failed", error=str(e))
        checks["redis"] = {"status": False, "error": str(e)}

    # Check Gemini API connectivity
    try:
        from app.services.embedding import embedding_service
        start = time.time()
        # Quick test with minimal text
        test_embedding = embedding_service.embed_query("test")
        latency = (time.time() - start) * 1000
        if test_embedding and len(test_embedding) == 768:
            checks["gemini_api"] = {"status": True, "latency_ms": round(latency, 2)}
        else:
            checks["gemini_api"] = {"status": False, "error": "Invalid embedding response"}
    except Exception as e:
        logger.error("gemini_api_readiness_check_failed", error=str(e))
        checks["gemini_api"] = {"status": False, "error": str(e)}

    # Check Celery workers
    try:
        from app.workers.celery_app import celery_app
        inspect = celery_app.control.inspect(timeout=2)
        active_workers = inspect.active()
        worker_count = len(active_workers) if active_workers else 0
        checks["celery_workers"] = {
            "status": worker_count > 0,
            "active_workers": worker_count
        }
        if worker_count == 0:
            logger.warning("celery_no_active_workers")
    except Exception as e:
        logger.error("celery_readiness_check_failed", error=str(e))
        checks["celery_workers"] = {"status": False, "error": str(e)}

    # Check S3/MinIO connectivity
    if settings.S3_ENDPOINT:
        try:
            import boto3
            from botocore.exceptions import ClientError
            s3_client = boto3.client(
                's3',
                endpoint_url=settings.S3_ENDPOINT,
                aws_access_key_id=settings.S3_ACCESS_KEY,
                aws_secret_access_key=settings.S3_SECRET_KEY,
                config=boto3.session.Config(connect_timeout=2, read_timeout=2)
            )
            start = time.time()
            # Check if bucket exists
            s3_client.head_bucket(Bucket=settings.S3_BUCKET)
            latency = (time.time() - start) * 1000
            checks["s3_storage"] = {"status": True, "latency_ms": round(latency, 2)}
        except Exception as e:
            logger.error("s3_readiness_check_failed", error=str(e))
            checks["s3_storage"] = {"status": False, "error": str(e)}
    else:
        # S3 not configured, mark as N/A
        checks["s3_storage"] = {"status": True, "note": "not_configured"}

    # Application is ready if critical services are up
    # Gemini API and S3 are non-critical (can degrade gracefully)
    critical_checks = [
        checks["database"]["status"],
        checks["redis"]["status"],
        checks["celery_workers"]["status"],
    ]

    is_ready = all(critical_checks)
    status_code = 200 if is_ready else 503

    return Response(
        content=JSONResponse(content={
            "status": "ready" if is_ready else "not_ready",
            "checks": checks
        }).body,
        status_code=status_code,
        media_type="application/json"
    )


@app.get("/health/detailed")
def detailed_health_check(
    current_user: User = Depends(AuthDeps.get_current_user),
):
    """
    Detailed health check with component status.

    Security: Requires authentication in ALL environments.
    Only accessible to authenticated users to prevent information disclosure.
    """
    from sqlalchemy import text

    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": str(current_user.id),
        "components": {
            "database": {"status": "unknown", "latency_ms": None},
            "redis": {"status": "unknown", "latency_ms": None},
            "celery": {"status": "unknown", "workers": 0},
        }
    }

    # Check database with latency
    try:
        import time
        from app.core.database import engine
        start = time.time()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        latency = (time.time() - start) * 1000
        health_status["components"]["database"] = {
            "status": "connected",
            "latency_ms": round(latency, 2)
        }
    except Exception as e:
        health_status["components"]["database"] = {
            "status": "error",
            "error": str(e)
        }
        health_status["status"] = "degraded"

    # Check Redis with latency
    try:
        import time
        import redis
        r = redis.from_url(
            settings.REDIS_URL,
            password=settings.REDIS_PASSWORD or None,
        )
        start = time.time()
        r.ping()
        latency = (time.time() - start) * 1000
        health_status["components"]["redis"] = {
            "status": "connected",
            "latency_ms": round(latency, 2)
        }
    except Exception as e:
        health_status["components"]["redis"] = {
            "status": "error",
            "error": str(e)
        }
        health_status["status"] = "degraded"

    # Check Celery workers
    try:
        from app.workers.celery_app import celery_app
        inspect = celery_app.control.inspect()
        active_workers = inspect.active()
        worker_count = len(active_workers) if active_workers else 0
        health_status["components"]["celery"] = {
            "status": "connected" if worker_count > 0 else "no_workers",
            "workers": worker_count
        }
        if worker_count == 0:
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["components"]["celery"] = {
            "status": "error",
            "error": str(e)
        }
        health_status["status"] = "degraded"

    return health_status
