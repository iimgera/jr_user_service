from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.user.model import User
from src.apps.user.schema import UserResponse, UserCreate, Token, UserUpdate
from src.apps.user.service import UserService
from src.core.security import decode_access_token
from src.dependencies.auth import admin_required, oauth2_scheme
from src.dependencies.database import get_db
from src.services.auth import authenticate_user, create_user_token

router = APIRouter()


@router.post("/token", response_model=Token)
async def login_for_access_token(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: AsyncSession = Depends(get_db)
):
    """Handles user authentication and returns an access token"""
    user = await authenticate_user(db, form_data.username, form_data.password)  # ✅ Await authentication
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_user_token(user)  # ✅ Generates token
    service = UserService(db)
    user = await service.get_user_by_username(form_data.username)  # ✅ Await database query

    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active
    }


@router.post("/user", response_model=UserResponse)
async def register_user(user: UserCreate, db: AsyncSession = Depends(get_db), _current_user: User = Depends(admin_required)):
    """Create a new user"""
    service = UserService(db)
    return await service.create_user(user)


@router.get("/user/me", response_model=UserResponse)
async def read_users_me(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    """Fetch current user details"""
    username = decode_access_token(token)
    if username is None:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    service = UserService(db)
    user = await service.get_user_by_username(username=username)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/users", response_model=dict)
async def list_users(page: int = 1, limit: int = 40, search: str = None, db: AsyncSession = Depends(get_db),
                     _current_user: User = Depends(admin_required)):
    """Fetch users with optional search"""
    service = UserService(db)
    users = await service.get_users(search, page, limit)
    return users


@router.patch("/user/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user: UserUpdate, db: AsyncSession = Depends(get_db),
                      _current_user: User = Depends(admin_required)):
    """Update user details"""
    service = UserService(db)
    return await service.update_user(user_id, user)


@router.delete("/user/{user_id}", response_model=UserResponse)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db),
                      _current_user: User = Depends(admin_required)):
    """Delete a user"""
    service = UserService(db)
    return await service.delete_user(user_id)
