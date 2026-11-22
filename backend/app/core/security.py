"""
Хешування паролів і генерація токенів сесій.

Використовується лише стандартна бібліотека Python:
  • PBKDF2-HMAC-SHA256 з випадковою «сіллю» та 200 000 ітерацій — пароль
    у БД ніколи не зберігається у відкритому вигляді;
  • secrets.token_urlsafe — криптографічно стійкий випадковий токен сесії.
Формат хешу: pbkdf2_sha256$<ітерації>$<сіль hex>$<хеш hex>.
"""

import hashlib
import hmac
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 200_000


def hash_password(password: str, *, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Порівняння за сталий час, щоб час відповіді не підказував, наскільки пароль схожий."""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
    except ValueError:
        return False
    if algorithm != ALGORITHM:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations))
    return hmac.compare_digest(digest.hex(), digest_hex)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)
