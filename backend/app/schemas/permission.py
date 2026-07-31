from datetime import datetime

from pydantic import BaseModel


class KBPermissionGrant(BaseModel):
    user_id: int
    can_read: bool = True
    can_write: bool = False


class KBPermissionRead(BaseModel):
    id: int
    kb_id: int
    user_id: int
    can_read: bool
    can_write: bool
    created_at: datetime

    model_config = {"from_attributes": True}
