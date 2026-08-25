"""Entrypoint for `celery -A celery_worker.celery worker` and
`celery -A celery_worker.celery beat`."""
from app import create_app
from app.celery_app import init_celery
import app.tasks  # noqa: F401  (registers tasks with celery)

flask_app = create_app()
celery = init_celery(flask_app)
