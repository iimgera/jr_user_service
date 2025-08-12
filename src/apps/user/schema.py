from typing import Optional

from pydantic import BaseModel, EmailStr

from src.apps.user.model import UserRole


class UserBase(BaseModel):
    username: str
    email: EmailStr
    role: UserRole
    is_active: bool


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int

    class Config:
        orm_mode = True


class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class Token(UserBase):
    access_token: str
    token_type: str
