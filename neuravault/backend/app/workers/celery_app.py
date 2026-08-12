from celery import Celery
from celery.schedules import crontab
from kombu import Queue

from app.core.config import settings

celery_app = Celery(
    "neuravault",
    broker=settings.REDIS_CONNECTION_URL,
    backend=settings.REDIS_CONNECTION_URL,
    include=["app.workers.tasks"],
)

celery_app.conf.task_queues = [
    Queue("default", routing_key="default"),
    Queue("ingestion", routing_key="ingestion"),
    Queue("embedding", routing_key="embedding"),
]

celery_app.conf.task_default_queue = "default"
celery_app.conf.task_default_routing_key = "default"

celery_app.conf.update(
    worker_prefetch_multiplier=1,
    worker_concurrency=4,
    task_track_started=True,
    task_time_limit=3600,
    task_soft_time_limit=3000,
)

celery_app.conf.beat_schedule = {
    "send-weekly-digest-every-monday": {
        "task": "app.workers.tasks.send_weekly_digest_task",
        "schedule": crontab(hour=9, minute=0, day_of_week=1),
    },
    "send-monthly-digest-first-of-month": {
        "task": "app.workers.tasks.send_monthly_digest_task",
        "schedule": crontab(hour=9, minute=0, day_of_month=1),
    },
    "build-knowledge-graphs-hourly": {
        "task": "app.workers.tasks.build_knowledge_graph_task",
        "schedule": 3600.0,
    },
}
