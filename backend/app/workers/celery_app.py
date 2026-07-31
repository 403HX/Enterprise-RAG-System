from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "rag_worker",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

# Import task modules so workers started with this Celery app register tasks immediately.
import app.workers.tasks  # noqa: E402,F401
