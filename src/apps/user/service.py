from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.apps.user.model import User
from src.apps.user.schema import UserCreate, UserUpdate
from src.core.security import get_password_hash
from src.services.pagination import PaginationService


class UserService:
    """Class-based User Service for database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db  # Store database session

    async def get_users(self, search: str = None, page: int = 1, limit: int = 10):
        """Fetch users with optional search filter, ordered by latest"""
        query = select(User).order_by(User.id.desc())

        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    User.username.ilike(search_term),
                    User.email.ilike(search_term)
                )
            )

        pagination = PaginationService(self.db, query, page, limit)
        return await pagination.paginate()

    async def create_user(self, user: UserCreate):
        """Create a new user with hashed password"""
        hashed_password = get_password_hash(user.password)
        user_data = user.model_dump(exclude={'password'})

        db_user = User(**user_data, hashed_password=hashed_password)
        self.db.add(db_user)
        try:
            await self.db.commit()
            await self.db.refresh(db_user)
        except Exception as e:
            await self.db.rollback()
            raise HTTPException(status_code=409, detail="Клиент с таким имя пользователя уже существует")

        return db_user

    async def get_user_by_username(self, username: str):
        """Fetch user by username asynchronously"""
        result = await self.db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int):
        """Fetch user by ID asynchronously"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def update_user(self, user_id: int, user_data: UserUpdate):
        """Update user details"""
        update_data = user_data.model_dump(exclude_unset=True)
        if "password" in update_data:
            update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

        await self.db.execute(
            User.__table__.update().where(User.id == user_id).values(update_data)
        )
        await self.db.commit()

        return await self.get_user_by_id(user_id)

    async def delete_user(self, user_id: int):
        """Delete user by ID"""
        user = await self.get_user_by_id(user_id)
        if user:
            await self.db.delete(user)
            await self.db.commit()
        return user
