from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.schemas.document import BatchDocumentRead, DocumentChunkRead, DocumentRead
from app.services.document_service import document_service
from app.workers.tasks import enqueue_document_processing

router = APIRouter()


@router.get("", response_model=list[DocumentRead])
def list_documents(kb_id: int | None = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return document_service.list_documents(db, current_user, kb_id)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(document_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return document_service.get_document(db, current_user, document_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkRead])
def list_document_chunks(document_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return document_service.list_document_chunks(db, current_user, document_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/upload", response_model=DocumentRead)
async def upload_document(
    background_tasks: BackgroundTasks,
    kb_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        document = await document_service.create_document(db, current_user, kb_id, file)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if enqueue_document_processing(document.id):
        document_service.mark_task_dispatch(db, document.id, "celery")
    else:
        document_service.mark_task_dispatch(db, document.id, "background")
        background_tasks.add_task(document_service.process_document, document.id)
    return document_service.get_document(db, current_user, document.id)


@router.post("/upload/batch", response_model=BatchDocumentRead)
async def upload_documents(
    background_tasks: BackgroundTasks,
    kb_id: int = Form(...),
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        documents = await document_service.create_documents(db, current_user, kb_id, files)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    for document in documents:
        if enqueue_document_processing(document.id):
            document_service.mark_task_dispatch(db, document.id, "celery")
        else:
            document_service.mark_task_dispatch(db, document.id, "background")
            background_tasks.add_task(document_service.process_document, document.id)
    refreshed = [document_service.get_document(db, current_user, item.id) for item in documents]
    return {"items": refreshed}


@router.post("/{document_id}/reparse", response_model=DocumentRead)
def reparse_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        document = document_service.reprocess_document(db, current_user, document_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if enqueue_document_processing(document.id):
        document_service.mark_task_dispatch(db, document.id, "celery")
    else:
        document_service.mark_task_dispatch(db, document.id, "background")
        background_tasks.add_task(document_service.process_document, document.id)
    return document_service.get_document(db, current_user, document.id)


@router.post("/reparse/batch", response_model=BatchDocumentRead)
def reparse_documents(
    background_tasks: BackgroundTasks,
    document_ids: list[int],
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        documents = document_service.reprocess_documents(db, current_user, document_ids)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    for document in documents:
        if enqueue_document_processing(document.id):
            document_service.mark_task_dispatch(db, document.id, "celery")
        else:
            document_service.mark_task_dispatch(db, document.id, "background")
            background_tasks.add_task(document_service.process_document, document.id)
    refreshed = [document_service.get_document(db, current_user, item.id) for item in documents]
    return {"items": refreshed}


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        document_service.delete_document(db, current_user, document_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"success": True}
