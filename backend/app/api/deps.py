"""
Залежності FastAPI для авторизації.

Клієнт передає токен сесії в заголовку:  Authorization: Bearer <token>
  • current_user  — будь-який увійшлий користувач, інакше 401;
  • require_admin — лише адміністратор, інакше 403;
  • ensure_owner_or_admin — клієнт має доступ лише до власних даних.
"""

from typing import Annotated, Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.domain.models.entities import User
from app.domain.models.enums import UserRole
from app.repositories import SessionRepository, UserRepository
from app.services.auth_service import AuthService

auth_service = AuthService(UserRepository(), SessionRepository())

# auto_error=False: відсутній токен обробляємо самі (українське повідомлення, код 401).
# Схема HTTPBearer також додає у Swagger кнопку «Authorize» для введення токена.
bearer_scheme = HTTPBearer(auto_error=False, description="Токен із відповіді POST /auth/login")


def bearer_token(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)] = None,
) -> Optional[str]:
    return credentials.credentials if credentials else None


def current_user(token: Annotated[Optional[str], Depends(bearer_token)] = None) -> User:
    user = auth_service.authenticate(token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Потрібно увійти в систему.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def ensure_owner_or_admin(user: User, owner_id: str) -> None:
    """Клієнт бачить і змінює лише своє; адміністратор — усе."""
    if user.role != UserRole.ADMIN and user.id != owner_id:
        raise HTTPException(status_code=403, detail="Немає доступу до даних іншого користувача.")


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Доступно лише адміністратору.")
    return user
