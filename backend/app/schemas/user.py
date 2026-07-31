from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserListItem(BaseModel):
    id: int
    username: str
    email: EmailStr | None = None
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserAdminUpdate(BaseModel):
    is_admin: bool
