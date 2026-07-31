from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_admin_user
from app.schemas.setting import (
    ModelConfigCreate,
    ModelConfigRead,
    ModelConfigUpdate,
    PromptSettingPayload,
    RetrievalSettingPayload,
    SettingsBundleRead,
)
from app.services.setting_service import setting_service

router = APIRouter()


@router.get("", response_model=SettingsBundleRead)
def get_settings(db: Session = Depends(get_db), _: object = Depends(get_admin_user)):
    return setting_service.list_settings_bundle(db)


@router.put("/retrieval", response_model=dict)
def update_retrieval_settings(
    payload: RetrievalSettingPayload,
    db: Session = Depends(get_db),
    _: object = Depends(get_admin_user),
):
    setting = setting_service.update_setting(db, "retrieval", payload.model_dump(), "检索与分块相关配置")
    return {"setting_key": setting.setting_key, "setting_value": setting.setting_value}


@router.put("/prompt", response_model=dict)
def update_prompt_settings(
    payload: PromptSettingPayload,
    db: Session = Depends(get_db),
    _: object = Depends(get_admin_user),
):
    setting = setting_service.update_setting(db, "prompt", payload.model_dump(), "Prompt 相关配置")
    return {"setting_key": setting.setting_key, "setting_value": setting.setting_value}


@router.get("/models", response_model=list[ModelConfigRead])
def list_model_configs(db: Session = Depends(get_db), _: object = Depends(get_admin_user)):
    return setting_service.list_model_configs(db)


@router.post("/models", response_model=ModelConfigRead)
def create_model_config(
    payload: ModelConfigCreate,
    db: Session = Depends(get_db),
    _: object = Depends(get_admin_user),
):
    return setting_service.create_model_config(db, payload)


@router.put("/models/{model_id}", response_model=ModelConfigRead)
def update_model_config(
    model_id: int,
    payload: ModelConfigUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(get_admin_user),
):
    try:
        return setting_service.update_model_config(db, model_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/models/{model_id}")
def delete_model_config(
    model_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(get_admin_user),
):
    try:
        setting_service.delete_model_config(db, model_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"success": True}
