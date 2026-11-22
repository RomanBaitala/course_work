"""
Реєстрація, вхід і вихід користувачів.

Самостійно зареєструватися може лише клієнт. Адміністраторів створює seed.py
(або інший адміністратор), інакше будь-хто міг би отримати доступ до адмінки.
"""

import re
from dataclasses import dataclass
from typing import Optional

from app.core.security import hash_password, verify_password
from app.domain.models.entities import User
from app.domain.models.enums import UserRole

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8


class AuthError(Exception):
    http_status = 400


class InvalidCredentialsError(AuthError):
    http_status = 401


class EmailTakenError(AuthError):
    http_status = 409


@dataclass
class AuthResult:
    user: User
    token: str


class AuthService:

    def __init__(self, user_repo, session_repo):
        self.users = user_repo
        self.sessions = session_repo

    def register(self, full_name: str, email: str, password: str, phone: str = "") -> AuthResult:
        full_name, email, phone = full_name.strip(), email.strip().lower(), phone.strip()
        if not full_name:
            raise AuthError("Вкажіть ім'я та прізвище.")
        if not EMAIL_RE.match(email):
            raise AuthError("Вкажіть коректну електронну пошту.")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise AuthError(f"Пароль має містити щонайменше {MIN_PASSWORD_LENGTH} символів.")
        if self.users.get_by_email(email):
            raise EmailTakenError("Користувач з такою поштою вже зареєстрований. Увійдіть або вкажіть іншу пошту.")

        user = self.users.save(User(full_name=full_name, email=email, phone=phone, role=UserRole.CLIENT))
        self.users.set_password_hash(user.id, hash_password(password))
        return AuthResult(user, self.sessions.create(user.id))

    def login(self, email: str, password: str) -> AuthResult:
        user = self.users.get_by_email(email.strip())
        # Однакова відповідь для невідомої пошти й неправильного пароля — не підказуємо, які акаунти існують
        if not user or not verify_password(password, self.users.get_password_hash(user.id)):
            raise InvalidCredentialsError("Неправильна пошта або пароль.")
        # Прострочені сесії інакше лишалися б у БД назавжди (видаляється лише та, з якою прийшли)
        self.sessions.delete_expired()
        return AuthResult(user, self.sessions.create(user.id))

    def logout(self, token: str) -> None:
        self.sessions.delete(token)

    def authenticate(self, token: Optional[str]) -> Optional[User]:
        """Користувач за токеном сесії або None, якщо токен відсутній чи недійсний."""
        if not token:
            return None
        user_id = self.sessions.get_user_id(token)
        return self.users.get_by_id(user_id) if user_id else None

    def set_password(self, user_id: str, password: str) -> None:
        """Встановлює пароль (використовується seed.py для демо-акаунтів)."""
        self.users.set_password_hash(user_id, hash_password(password))
