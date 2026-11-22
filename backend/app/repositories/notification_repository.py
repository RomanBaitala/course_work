"""
Репозиторій сповіщень гостю.
Сповіщення створює слухач подій NotificationListener (Observer), а кабінет гостя їх читає.
"""

import json
from datetime import datetime
from typing import List, Optional

from app.database.connection import DatabaseManager, db_manager
from app.domain.events.listeners import Notification


class NotificationRepository:

    def __init__(self, manager: DatabaseManager = db_manager):
        self.manager = manager

    _INSERT = """
        INSERT INTO notifications (user_id, booking_id, event_type, subject, message, channels, sent_at)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """

    def add(self, notification: Notification) -> Notification:
        with self.manager.connection() as conn:
            notification.id = conn.execute(self._INSERT, self._params(notification)).lastrowid
        return notification

    def add_many(self, notifications: List[Notification]) -> None:
        """Зберігає багато сповіщень однією транзакцією (наповнення демо-даних)."""
        with self.manager.connection() as conn:
            conn.executemany(self._INSERT, [self._params(n) for n in notifications])

    @staticmethod
    def _params(n: Notification) -> tuple:
        return (n.user_id, n.booking_id, n.event_type, n.subject, n.message,
                json.dumps(n.channels), n.sent_at.isoformat())

    def get_by_user(self, user_id: str, limit: Optional[int] = None) -> List[Notification]:
        """Сповіщення користувача, найновіші першими."""
        sql = "SELECT * FROM notifications WHERE user_id = ? ORDER BY sent_at DESC, id DESC"
        params: tuple = (user_id,)
        if limit is not None:
            sql += " LIMIT ?"
            params += (limit,)
        with self.manager.connection() as conn:
            return [self._from_row(row) for row in conn.execute(sql, params).fetchall()]

    @staticmethod
    def _from_row(row) -> Notification:
        return Notification(
            id=row["id"],
            user_id=row["user_id"],
            booking_id=row["booking_id"],
            event_type=row["event_type"],
            subject=row["subject"],
            message=row["message"],
            channels=json.loads(row["channels"]),
            sent_at=datetime.fromisoformat(row["sent_at"]),
        )
