"""
Репозиторій журналу бонусного рахунку (таблиця loyalty_transactions).
Записи додають BookingService (списання) та LoyaltyBonusListener (нарахування, повернення),
а кабінет гостя показує їх як історію бонусів.
"""

from datetime import datetime
from typing import List, Optional

from app.database.connection import DatabaseManager, db_manager
from app.domain.models.entities import BonusTransaction
from app.domain.models.enums import BonusOperation


class LoyaltyTransactionRepository:

    _INSERT = """
        INSERT INTO loyalty_transactions (user_id, booking_id, operation, points, balance_after, created_at)
        VALUES (?, ?, ?, ?, ?, ?);
    """

    def __init__(self, manager: DatabaseManager = db_manager):
        self.manager = manager

    def add(self, transaction: BonusTransaction) -> BonusTransaction:
        with self.manager.connection() as conn:
            transaction.id = conn.execute(self._INSERT, self._params(transaction)).lastrowid
        return transaction

    def add_many(self, transactions: List[BonusTransaction]) -> None:
        """Зберігає багато записів однією транзакцією (наповнення демо-даних)."""
        with self.manager.connection() as conn:
            conn.executemany(self._INSERT, [self._params(t) for t in transactions])

    def get_by_user(self, user_id: str, limit: Optional[int] = None) -> List[BonusTransaction]:
        """Операції гостя, найновіші першими."""
        sql = "SELECT * FROM loyalty_transactions WHERE user_id = ? ORDER BY created_at DESC, id DESC"
        params: tuple = (user_id,)
        if limit is not None:
            sql += " LIMIT ?"
            params += (limit,)
        with self.manager.connection() as conn:
            return [self._from_row(row) for row in conn.execute(sql, params).fetchall()]

    @staticmethod
    def _params(t: BonusTransaction) -> tuple:
        return (t.user_id, t.booking_id, t.operation.value, round(t.points, 2),
                round(t.balance_after, 2), t.created_at.isoformat())

    @staticmethod
    def _from_row(row) -> BonusTransaction:
        return BonusTransaction(
            id=row["id"],
            user_id=row["user_id"],
            booking_id=row["booking_id"],
            operation=BonusOperation(row["operation"]),
            points=float(row["points"]),
            balance_after=float(row["balance_after"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )
