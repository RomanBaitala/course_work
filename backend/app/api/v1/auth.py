"""
Endpoints for registration, login and logout.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import auth_service, bearer_token, current_user
from app.api.v1.schemas import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.api.v1.users import _user_to_response
from app.domain.models.entities import User
from app.services.auth_service import AuthError

router = APIRouter(prefix="/auth", tags=["Auth"])


def _auth_error(e: AuthError) -> HTTPException:
    return HTTPException(status_code=e.http_status, detail=str(e))


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED,
             summary="Зареєструватися (лише клієнт)")
def register(req: RegisterRequest):
    """Створює акаунт клієнта й одразу видає токен сесії."""
    try:
        result = auth_service.register(req.full_name, req.email, req.password, req.phone)
    except AuthError as e:
        raise _auth_error(e)
    return AuthResponse(token=result.token, user=_user_to_response(result.user))


@router.post("/login", response_model=AuthResponse, summary="Увійти")
def login(req: LoginRequest):
    """Повертає токен сесії. Його треба передавати в заголовку `Authorization: Bearer <token>`."""
    try:
        result = auth_service.login(req.email, req.password)
    except AuthError as e:
        raise _auth_error(e)
    return AuthResponse(token=result.token, user=_user_to_response(result.user))


@router.post("/logout", summary="Вийти")
def logout(token: Annotated[Optional[str], Depends(bearer_token)] = None):
    """Видаляє сесію — токен одразу перестає діяти."""
    if token:
        auth_service.logout(token)
    return {"message": "Ви вийшли з системи."}


@router.get("/me", response_model=UserResponse, summary="Поточний користувач")
def me(user: Annotated[User, Depends(current_user)]):
    return _user_to_response(user)
