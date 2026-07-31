from app.core.config import settings
from app.services.document_service import document_service
from app.workers.celery_app import celery_app


@celery_app.task(name="document.process")
def process_document_task(document_id: int) -> None:
    document_service.process_document(document_id)


def enqueue_document_processing(document_id: int) -> bool:
    if not settings.enable_celery_tasks:
        return False
    try:
        process_document_task.delay(document_id)
        return True
    except Exception:  # noqa: BLE001
        return False
