"""
Репозиторій для роботи з готельними номерами в базі даних (RoomRepository).
Категорія номера посилається на довідник room_types, а зручності зберігаються
окремими рядками в room_amenities (зв'язок з довідником amenities).
"""

import json
from typing import Dict, Iterable, List, Optional, Set

from app.database.connection import DatabaseManager, db_manager
from app.domain.factories.room_factory import RoomFactoryProvider
from app.domain.models.entities import Room
from app.domain.models.enums import Amenity, RoomStatus, RoomType


class RoomRepository:
    """Клас для збереження, отримання та фільтрації номерів готелю."""

    def __init__(self, manager: DatabaseManager = db_manager):
        self.manager = manager

    def _row_to_entity(self, row, amenities: Set[Amenity]) -> Room:
        """
        Перетворює рядок бази даних у доменний об'єкт.
        Об'єкт створюється через фабрику, тож повертається клас відповідної категорії
        (EconomyRoom / StandardRoom / DeluxeRoom), а не «безликий» Room.
        """
        return RoomFactoryProvider.create_room(
            RoomType(row["room_type"]),
            row["room_number"],
            base_price=float(row["base_price_per_night"]),
            capacity=int(row["capacity"]),
            description=row["description"],
            amenities=amenities,
            status=RoomStatus(row["status"]),
            photo_urls=json.loads(row["photo_urls"]),
            id=row["id"],
        )

    def _to_entities(self, conn, rows) -> List[Room]:
        """Підвантажує зручності для всіх номерів одним запитом і збирає об'єкти."""
        ids = [row["id"] for row in rows]
        amenities: Dict[str, Set[Amenity]] = {room_id: set() for room_id in ids}
        if ids:
            marks = ", ".join("?" * len(ids))
            for link in conn.execute(
                f"SELECT room_id, amenity_code FROM room_amenities WHERE room_id IN ({marks});", ids
            ):
                amenities[link["room_id"]].add(Amenity(link["amenity_code"]))
        return [self._row_to_entity(row, amenities[row["id"]]) for row in rows]

    def _get_one(self, where: str, value: str) -> Optional[Room]:
        with self.manager.connection() as conn:
            rows = conn.execute(f"SELECT * FROM rooms WHERE {where} = ?", (value,)).fetchall()
            return self._to_entities(conn, rows)[0] if rows else None

    def get_by_id(self, room_id: str) -> Optional[Room]:
        """Отримує номер за його ідентифікатором."""
        return self._get_one("id", room_id)

    def get_by_number(self, room_number: str) -> Optional[Room]:
        """Отримує номер за номером кімнати (напр. '201')."""
        return self._get_one("room_number", room_number)

    def save(self, room: Room) -> Room:
        """Зберігає новий або оновлює існуючий номер разом з переліком зручностей."""
        photos_json = json.dumps(room.photo_urls, ensure_ascii=False)

        with self.manager.connection() as conn:
            conn.execute(
                """
                INSERT INTO rooms (id, room_number, room_type, base_price_per_night, capacity, description, status, photo_urls)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    room_number = excluded.room_number,
                    room_type = excluded.room_type,
                    base_price_per_night = excluded.base_price_per_night,
                    capacity = excluded.capacity,
                    description = excluded.description,
                    status = excluded.status,
                    photo_urls = excluded.photo_urls;
                """,
                (
                    room.id,
                    room.room_number,
                    room.room_type.value,
                    room.base_price_per_night,
                    room.capacity,
                    room.description,
                    room.status.value,
                    photos_json,
                ),
            )
            conn.execute("DELETE FROM room_amenities WHERE room_id = ?;", (room.id,))
            conn.executemany(
                "INSERT INTO room_amenities (room_id, amenity_code) VALUES (?, ?);",
                [(room.id, a.value) for a in sorted(room.amenities, key=lambda a: a.value)],
            )
        return room

    def get_all(
        self,
        room_type: Optional[RoomType] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        min_capacity: Optional[int] = None,
        amenities: Optional[Iterable[Amenity]] = None,
        only_available: bool = False,
    ) -> List[Room]:
        """
        Повертає список номерів із гнучкою фільтрацією.
        amenities — номер має мати всі перелічені зручності (перевіряється в SQL через room_amenities).
        """
        query = "SELECT * FROM rooms WHERE 1=1"
        params: list = []

        if room_type:
            query += " AND room_type = ?"
            params.append(room_type.value)
        if min_price is not None:
            query += " AND base_price_per_night >= ?"
            params.append(min_price)
        if max_price is not None:
            query += " AND base_price_per_night <= ?"
            params.append(max_price)
        if min_capacity is not None:
            query += " AND capacity >= ?"
            params.append(min_capacity)
        for amenity in set(amenities or ()):
            query += " AND EXISTS (SELECT 1 FROM room_amenities ra WHERE ra.room_id = rooms.id AND ra.amenity_code = ?)"
            params.append(amenity.value)
        if only_available:
            query += " AND status = ?"
            params.append(RoomStatus.AVAILABLE.value)

        query += " ORDER BY base_price_per_night ASC;"

        with self.manager.connection() as conn:
            return self._to_entities(conn, conn.execute(query, params).fetchall())

    def get_room_types(self) -> List[dict]:
        """Довідник категорій номерів: код і назва в порядку показу."""
        return self._dictionary("room_types")

    def get_amenities(self) -> List[dict]:
        """Довідник зручностей: код і назва в порядку показу."""
        return self._dictionary("amenities")

    def _dictionary(self, table: str) -> List[dict]:
        with self.manager.connection() as conn:
            rows = conn.execute(f"SELECT code, name FROM {table} ORDER BY sort_order, code;").fetchall()
            return [{"code": row["code"], "name": row["name"]} for row in rows]

    def update_status(self, room_id: str, status: RoomStatus) -> bool:
        """Оновлює експлуатаційний статус номера."""
        with self.manager.connection() as conn:
            cursor = conn.execute(
                "UPDATE rooms SET status = ? WHERE id = ?", (status.value, room_id)
            )
            return cursor.rowcount > 0

    def delete(self, room_id: str) -> bool:
        """
        Видаляє номер. Номер з історією бронювань видалити не можна — його слід
        перевести у статус maintenance, щоб не зламати звіти та історію гостей.
        """
        with self.manager.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS c FROM bookings WHERE room_id = ?", (room_id,)).fetchone()
            if row["c"]:
                raise ValueError("Номер має історію бронювань, тому його не можна видалити. Переведіть його у стан «На обслуговуванні».")
            cursor = conn.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
            return cursor.rowcount > 0
