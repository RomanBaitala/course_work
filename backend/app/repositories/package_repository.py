"""
Репозиторій готових пакетів проживання (таблиці service_packages, package_services,
package_room_types). Послуги пакета зберігаються в тому порядку, в якому їх задали.
"""

from typing import Dict, List, Optional

from app.database.connection import DatabaseManager, db_manager
from app.domain.builders.packages import StayPackage
from app.domain.models.enums import RoomType


class PackageRepository:

    def __init__(self, manager: DatabaseManager = db_manager):
        self.manager = manager

    def save(self, package: StayPackage) -> StayPackage:
        """Додає або оновлює пакет разом з його послугами та категоріями номерів."""
        with self.manager.connection() as conn:
            conn.execute(
                """
                INSERT INTO service_packages (code, title, description, min_nights) VALUES (?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description,
                    min_nights = excluded.min_nights;
                """,
                (package.code, package.title, package.description, package.min_nights),
            )
            conn.execute("DELETE FROM package_services WHERE package_code = ?;", (package.code,))
            conn.executemany("INSERT INTO package_services (package_code, service_id) VALUES (?, ?);",
                             [(package.code, service_id) for service_id in package.service_ids])
            conn.execute("DELETE FROM package_room_types WHERE package_code = ?;", (package.code,))
            conn.executemany("INSERT INTO package_room_types (package_code, room_type) VALUES (?, ?);",
                             [(package.code, t.value) for t in sorted(package.room_types, key=lambda t: t.value)])
        return package

    def get_by_code(self, code: str) -> Optional[StayPackage]:
        found = self._load("WHERE code = ?", (code,))
        return found[0] if found else None

    def get_all(self) -> List[StayPackage]:
        """Усі пакети в порядку додавання."""
        return self._load("", ())

    def codes(self) -> List[str]:
        return [p.code for p in self.get_all()]

    def _load(self, where: str, params: tuple) -> List[StayPackage]:
        with self.manager.connection() as conn:
            rows = conn.execute(f"SELECT * FROM service_packages {where} ORDER BY rowid;", params).fetchall()
            services: Dict[str, list] = {row["code"]: [] for row in rows}
            room_types: Dict[str, set] = {row["code"]: set() for row in rows}
            for link in conn.execute("SELECT package_code, service_id FROM package_services ORDER BY rowid;"):
                if link["package_code"] in services:
                    services[link["package_code"]].append(link["service_id"])
            for link in conn.execute("SELECT package_code, room_type FROM package_room_types;"):
                if link["package_code"] in room_types:
                    room_types[link["package_code"]].add(RoomType(link["room_type"]))
        return [
            StayPackage(
                code=row["code"],
                title=row["title"],
                description=row["description"],
                service_ids=tuple(services[row["code"]]),
                room_types=frozenset(room_types[row["code"]]),
                min_nights=int(row["min_nights"]),
            )
            for row in rows
        ]
