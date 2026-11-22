"""
Залежності FastAPI для авторизації.

Клієнт передає токен сесії в заголовку:  Authorization: Bearer <token>
  • current_user  — будь-який увійшлий користувач, інакше 401;
  • require_admin — лише адміністратор, інакше 403.
"""

from typing import Annotated, Optional

from fastapi import Depends, Header, HTTPException

from app.domain.models.entities import User
from app.domain.models.enums import UserRole
from app.repositories import SessionRepository, UserRepository
from app.services.auth_service import AuthService

auth_service = AuthService(UserRepository(), SessionRepository())


def bearer_token(authorization: Annotated[Optional[str], Header()] = None) -> Optional[str]:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def current_user(token: Annotated[Optional[str], Depends(bearer_token)] = None) -> User:
    user = auth_service.authenticate(token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Потрібно увійти в систему.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Доступно лише адміністратору.")
    return user
