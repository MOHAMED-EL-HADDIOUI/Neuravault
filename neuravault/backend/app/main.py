"""
Neuravault API - Main Application Entry Point

Security features enabled:
- CORS restriction to allowed origins only
- Security headers middleware
- Rate limiting
- Input validation
- SSRF protection
- Global exception handling
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
import traceback
import logging

from app.core.config import settings
from app.core.rate_limit import RateLimitMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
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
)

logger = logging.getLogger(__name__)

# Determine if we're in production
is_production = settings.ENVIRONMENT.lower() == "production"

# Define allowed origins based on environment
if is_production:
    ALLOWED_ORIGINS = {
        "https://neuravault.app",
        "https://www.neuravault.app",
        "https://app.neuravault.app",
        "https://api.neuravault.app",
    }
else:
    ALLOWED_ORIGINS = {
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    }


app = FastAPI(
    title="Neuravault API",
    description="AI-powered personal knowledge management platform",
    version="1.0.0",
    docs_url="/docs" if not is_production else None,
    redoc_url="/redoc" if not is_production else None,
    openapi_url="/openapi.json" if not is_production else None,
)

# Security headers middleware (add first for best protection)
app.add_middleware(
    SecurityHeadersMiddleware,
    production=is_production,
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
    # Log the full error
    logger.error(
        f"Unhandled exception: {exc}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "client": request.client.host if request.client else None,
        },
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
    """Basic health check - no sensitive information exposed."""
    return {"status": "healthy"}


@app.get("/health/detailed")
def detailed_health_check():
    """
    Detailed health check — requires authentication in any environment
    except local development. Prevents exposure of internal system state
    in staging, QA, or misconfigured deployments.
    """
    # SECURITY: Protect in all non-local environments, not just "production".
    # "staging", "prod", "qa", etc. all expose internal state.
    if settings.ENVIRONMENT not in ("local", "development"):
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Authentication required")
    
    health_status = {
        "database": "unknown",
        "redis": "unknown",
        "status": "healthy",
    }
    
    # Check database
    try:
        from app.core.database import engine
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check Redis
    try:
        import redis
        from app.core.config import settings
        r = redis.from_url(settings.REDIS_URL)
        r.ping()
        health_status["redis"] = "connected"
    except Exception as e:
        health_status["redis"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status
