"""
ClosedLoop Celery App Setup.
Configures background workers for event normalization, deduplication, and the daily decay beat job.
"""
import os
from celery import Celery
from celery.schedules import crontab

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "closedloop_worker",
    broker=redis_url,
    backend=redis_url,
    include=["server.worker.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Daily beat schedule for engagement decay calculation
celery_app.conf.beat_schedule = {
    "daily_exponential_decay": {
        "task": "server.worker.tasks.recalculate_engagement_temperature",
        "schedule": crontab(hour=0, minute=0), # Run at midnight UTC daily
    },
    "weekly_model_retrain": {
        "task": "server.worker.tasks.retrain_cox_model",
        "schedule": crontab(day_of_week='sunday', hour=2, minute=0), # Every Sunday 2AM
    },
    "monthly_data_anonymization": {
        "task": "server.worker.tasks.anonymize_stale_events",
        "schedule": crontab(day_of_month='1', hour=3, minute=0), # 1st of every month
    }
}
