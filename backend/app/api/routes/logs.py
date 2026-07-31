from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.schemas.log import GenerationLogRead, RetrievalLogRead
from app.services.log_service import log_service

router = APIRouter()


@router.get("/retrievals")
def list_retrieval_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = log_service.list_retrieval_logs(db, current_user, page, page_size)
    data["items"] = [RetrievalLogRead.model_validate(item).model_dump() for item in data["items"]]
    return data


@router.get("/generations")
def list_generation_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = log_service.list_generation_logs(db, current_user, page, page_size)
    data["items"] = [GenerationLogRead.model_validate(item).model_dump() for item in data["items"]]
    return data
