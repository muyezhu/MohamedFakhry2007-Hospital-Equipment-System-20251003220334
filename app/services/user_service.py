from typing import List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app import db
from app.models.user import User
from app.models.role import Role


class UserService:
    """Service layer for managing users."""

    @staticmethod
    def _serialize_user(user: User) -> dict:
        return {
            "id": user.id,
            "username": user.username,
            "role": {
                "id": user.role.id,
                "name": user.role.name,
            } if user.role else None,
        }

    @classmethod
    def list_users(cls) -> List[dict]:
        users = User.query.options(joinedload(User.role)).all()
        return [cls._serialize_user(user) for user in users]

    @classmethod
    def create_user(cls, username: str, password: str, role_id: int) -> dict:
        if not username or not password:
            raise ValueError("Username and password are required")

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            raise ValueError("Username already exists")

        role = Role.query.get(role_id)
        if role is None:
            raise ValueError("Invalid role_id")

        user = User(username=username, role=role)
        user.set_password(password)

        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValueError("Failed to create user due to database integrity error")

        db.session.refresh(user)
        return cls._serialize_user(user)

    @classmethod
    def update_user(cls, user_id: int, username: Optional[str] = None,
                    password: Optional[str] = None, role_id: Optional[int] = None) -> dict:
        user = User.query.get(user_id)
        if user is None:
            raise LookupError("User not found")

        if username:
            existing_user = User.query.filter(User.id != user_id, User.username == username).first()
            if existing_user:
                raise ValueError("Username already exists")
            user.username = username

        if password:
            user.set_password(password)

        if role_id is not None:
            role = Role.query.get(role_id)
            if role is None:
                raise ValueError("Invalid role_id")
            user.role = role

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValueError("Failed to update user due to database integrity error")

        db.session.refresh(user)
        return cls._serialize_user(user)

    @classmethod
    def delete_user(cls, user_id: int) -> None:
        user = User.query.get(user_id)
        if user is None:
            raise LookupError("User not found")

        db.session.delete(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValueError("Failed to delete user due to database integrity error")
