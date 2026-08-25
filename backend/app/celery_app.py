from celery import Celery
from app.config import Config

celery = Celery(
    "insightops",
    broker=Config.CELERY_BROKER_URL,
    backend=Config.CELERY_RESULT_BACKEND,
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Scheduled jobs (Celery beat). Times are UTC.
celery.conf.beat_schedule = {
    "daily-report-and-anomaly-check": {
        "task": "app.tasks.generate_daily_report",
        "schedule": 60 * 60 * 24,  # every 24 hours; use crontab for a fixed time (see README)
    },
}


def init_celery(app):
    """Bind Celery tasks to the Flask app context so DB/config are available."""
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery
