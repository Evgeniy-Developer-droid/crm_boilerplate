from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "crm_boilerplate",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.conf.beat_schedule = {
    "dispatch-reminders-24h": {
        "task": "notifications.dispatch_reminders_24h",
        "schedule": 600.0,  # must match _BEAT_TICK_MINUTES in app/workers/tasks.py
    },
    "dispatch-reminders-1h": {
        "task": "notifications.dispatch_reminders_1h",
        "schedule": 600.0,
    },
}

# Imported for its side effect of registering @celery_app.task definitions. Placed at the
# bottom to avoid a circular import: tasks.py imports `celery_app` from this module.
from app.workers import tasks  # noqa: E402,F401
