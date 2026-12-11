"""User data-access repository."""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.user import User


class UserRepository:
    """Encapsulates SQLAlchemy queries for User entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        stmt = select(User).options(joinedload(User.pharmacies)).where(User.id == user_id)
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).options(joinedload(User.pharmacies)).where(User.email == email.lower())
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user
