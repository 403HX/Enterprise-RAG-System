from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.metrics import HealthRead, MetricsRead
from app.services.monitor_service import monitor_service

router = APIRouter()


@router.get("", response_model=HealthRead)
def health(db: Session = Depends(get_db)):
    return monitor_service.get_health(db)


@router.get("/metrics", response_model=MetricsRead)
def metrics(db: Session = Depends(get_db)):
    return monitor_service.get_metrics(db)
