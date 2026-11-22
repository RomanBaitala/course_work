"""
Репозиторій сесій входу.
Сесія — випадковий токен, прив'язаний до користувача, з терміном дії.
Вихід із системи видаляє сесію, тож токен одразу перестає діяти.
"""

from datetime import datetime, timedelta
from typing import Optional

from app.core.security import new_session_token
from app.database.connection import DatabaseManager, db_manager

SESSION_TTL = timedelta(days=7)


class SessionRepository:

    def __init__(self, manager: DatabaseManager = db_manager):
        self.manager = manager

    def create(self, user_id: str, ttl: timedelta = SESSION_TTL) -> str:
        token = new_session_token()
        now = datetime.now()
        with self.manager.connection() as conn:
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?);",
                (token, user_id, now.isoformat(), (now + ttl).isoformat()),
            )
        return token

    def get_user_id(self, token: str) -> Optional[str]:
        """ID користувача для чинного токена; прострочена сесія видаляється."""
        with self.manager.connection() as conn:
            row = conn.execute("SELECT user_id, expires_at FROM sessions WHERE token = ?", (token,)).fetchone()
            if not row:
                return None
            if datetime.fromisoformat(row["expires_at"]) <= datetime.now():
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                return None
            return row["user_id"]

    def delete_expired(self) -> int:
        """Прибирає з БД усі прострочені сесії; повертає, скільки видалено."""
        with self.manager.connection() as conn:
            return conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (datetime.now().isoformat(),)).rowcount

    def delete(self, token: str) -> bool:
        with self.manager.connection() as conn:
            return conn.execute("DELETE FROM sessions WHERE token = ?", (token,)).rowcount > 0
