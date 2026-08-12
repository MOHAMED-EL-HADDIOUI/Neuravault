"""
Prometheus Metrics Endpoint

Exposes application metrics for Prometheus scraping.
"""
import psutil
import secrets
import time
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

from app.core.config import settings

router = APIRouter(tags=["metrics"])
LOCAL_METRICS_CLIENTS = {"127.0.0.1", "::1", "localhost"}
DEV_ENVIRONMENTS = {"local", "development", "dev"}

# HTTP metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# Search metrics
search_total = Counter('search_total', 'Total searches performed')
search_zero_results_total = Counter('search_zero_results_total', 'Searches returning zero results')
search_duration_seconds = Histogram('search_duration_seconds', 'Search duration in seconds')

# Embedding metrics
embedding_api_calls_total = Counter('embedding_api_calls_total', 'Total embedding API calls', ['provider'])
embedding_api_errors_total = Counter('embedding_api_errors_total', 'Embedding API errors', ['provider'])
embedding_cache_hits_total = Counter('embedding_cache_hits_total', 'Embedding cache hits')
embedding_cache_misses_total = Counter('embedding_cache_misses_total', 'Embedding cache misses')

# System metrics
cpu_usage_percent = Gauge('cpu_usage_percent', 'CPU usage percentage')
memory_usage_percent = Gauge('memory_usage_percent', 'Memory usage percentage')
memory_usage_bytes = Gauge('memory_usage_bytes', 'Memory usage in bytes')

# Database metrics
db_connections_active = Gauge('db_connections_active', 'Active database connections')
db_query_duration_seconds = Histogram('db_query_duration_seconds', 'Database query duration')

# Celery metrics
celery_queue_length = Gauge('celery_queue_length', 'Celery queue length', ['queue'])
celery_tasks_total = Counter('celery_tasks_total', 'Total Celery tasks', ['task', 'status'])


def _extract_bearer_token(authorization: str | None) -> str | None:
    if authorization and authorization.startswith("Bearer "):
        return authorization[7:].strip()
    return None


def require_metrics_access(
    request: Request,
    authorization: str | None = Header(default=None),
    x_metrics_token: str | None = Header(default=None),
):
    token = x_metrics_token or _extract_bearer_token(authorization)

    if settings.METRICS_AUTH_TOKEN:
        if token and secrets.compare_digest(token, settings.METRICS_AUTH_TOKEN):
            return
        raise HTTPException(status_code=404, detail="Not found")

    if (
        settings.ENVIRONMENT in DEV_ENVIRONMENTS
        and request.client
        and request.client.host in LOCAL_METRICS_CLIENTS
    ):
        return

    raise HTTPException(status_code=404, detail="Not found")


@router.get("/metrics")
async def metrics(_: None = Depends(require_metrics_access)):
    """
    Prometheus metrics endpoint.

    Returns metrics in Prometheus text format.
    """
    # Update system metrics
    cpu_usage_percent.set(psutil.cpu_percent(interval=0.1))
    memory = psutil.virtual_memory()
    memory_usage_percent.set(memory.percent)
    memory_usage_bytes.set(memory.used)

    # Generate Prometheus metrics
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Middleware to track HTTP metrics
async def track_http_metrics(request, call_next):
    """Middleware to track HTTP request metrics."""
    start_time = time.time()

    response = await call_next(request)

    duration = time.time() - start_time

    http_requests_total.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()

    http_request_duration_seconds.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)

    return response
