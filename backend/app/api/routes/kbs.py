from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.schemas.kb import KBCreate, KBRead, KBUpdate
from app.schemas.permission import KBPermissionGrant, KBPermissionRead
from app.services.kb_service import kb_service

router = APIRouter()


@router.get("", response_model=list[KBRead])
def list_kbs(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return kb_service.list_kbs(db, current_user)


@router.post("", response_model=KBRead)
def create_kb(payload: KBCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return kb_service.create_kb(db, current_user, payload)


@router.get("/{kb_id}", response_model=KBRead)
def get_kb(kb_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        kb = kb_service.get_kb(db, current_user, kb_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if not kb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    return kb


@router.put("/{kb_id}", response_model=KBRead)
def update_kb(kb_id: int, payload: KBUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        kb = kb_service.update_kb(db, current_user, kb_id, payload)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if not kb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    return kb


@router.delete("/{kb_id}")
def delete_kb(kb_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        kb_service.delete_kb(db, current_user, kb_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"success": True}


@router.get("/{kb_id}/permissions", response_model=list[KBPermissionRead])
def list_permissions(kb_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return kb_service.list_permissions(db, current_user, kb_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{kb_id}/permissions", response_model=KBPermissionRead)
def grant_permission(
    kb_id: int,
    payload: KBPermissionGrant,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return kb_service.grant_permission(db, current_user, kb_id, payload.user_id, payload.can_read, payload.can_write)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{kb_id}/permissions/{permission_id}")
def revoke_permission(
    kb_id: int,
    permission_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        kb_service.revoke_permission(db, current_user, kb_id, permission_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"success": True}
