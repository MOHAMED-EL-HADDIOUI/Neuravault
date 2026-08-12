"""
Database query performance logging for development.

Logs slow queries to help identify N+1 queries and optimization opportunities.
"""
from sqlalchemy import event
from sqlalchemy.engine import Engine
import time
import logging

from .config import settings
from .logging import get_logger

logger = get_logger(__name__)

# Threshold for slow query logging (in seconds)
SLOW_QUERY_THRESHOLD = 0.1  # 100ms


def setup_query_logging():
    """
    Set up SQLAlchemy query logging for development.

    Only enabled in development/local environments.
    Logs queries that take longer than SLOW_QUERY_THRESHOLD.
    """
    if settings.ENVIRONMENT not in ("local", "development"):
        return

    @event.listens_for(Engine, "before_cursor_execute")
    def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        conn.info.setdefault("query_start_time", []).append(time.time())

    @event.listens_for(Engine, "after_cursor_execute")
    def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        total_time = time.time() - conn.info["query_start_time"].pop()

        if total_time > SLOW_QUERY_THRESHOLD:
            logger.warning(
                "slow_query",
                duration_ms=round(total_time * 1000, 2),
                query=statement[:200],  # Truncate long queries
                parameters=str(parameters)[:100] if parameters else None,
            )

    logger.info(f"Query performance logging enabled (threshold: {SLOW_QUERY_THRESHOLD * 1000}ms)")
