from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_admin_user
from app.schemas.user import UserAdminUpdate, UserListItem
from app.services.user_service import user_service

router = APIRouter()


@router.get("", response_model=list[UserListItem])
def list_users(db: Session = Depends(get_db), _: object = Depends(get_admin_user)):
    return user_service.list_users(db)


@router.put("/{user_id}/admin", response_model=UserListItem)
def update_admin(
    user_id: int,
    payload: UserAdminUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(get_admin_user),
):
    try:
        return user_service.update_admin_status(db, user_id, payload.is_admin)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
