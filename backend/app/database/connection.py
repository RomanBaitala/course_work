"""
Керування базою даних SQLite для системи управління готелем.
Створює таблиці, керує з'єднанням та транзакціями.
"""

from contextlib import contextmanager
import json
import os
import sqlite3
from typing import Generator

# Шлях можна перевизначити змінною середовища HOTEL_DB_PATH (напр. для окремої тестової БД)
DEFAULT_DB_PATH = os.getenv(
    "HOTEL_DB_PATH",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "hotel.db")),
)


class DatabaseManager:
    """Клас для ініціалізації та взаємодії з базою даних SQLite."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        """Створює нове з'єднання з базою даних з увімкненими foreign keys."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Контекстний менеджер для безпечної роботи із транзакціями."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """Створює схему таблиць у базі даних, якщо вони ще не існують."""
        schema_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT DEFAULT '',
            role TEXT NOT NULL DEFAULT 'client',
            loyalty_tier TEXT NOT NULL DEFAULT 'standard',
            bonus_points REAL DEFAULT 0.0,
            password_hash TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );

        -- Сесії входу: токен видається при вході / реєстрації і передається в заголовку Authorization
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        -- Довідники: категорії номерів і зручності (код, назва, порядок показу).
        -- Їх заповнює init_db з переліків RoomType та Amenity, тож код і БД не розходяться.
        CREATE TABLE IF NOT EXISTS room_types (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS amenities (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS rooms (
            id TEXT PRIMARY KEY,
            room_number TEXT UNIQUE NOT NULL,
            room_type TEXT NOT NULL,
            base_price_per_night REAL NOT NULL,
            capacity INTEGER NOT NULL DEFAULT 2,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'available',
            photo_urls TEXT DEFAULT '[]',
            FOREIGN KEY (room_type) REFERENCES room_types(code) ON DELETE RESTRICT
        );

        -- Зручності номера (зв'язок «багато до багатьох» між rooms і amenities)
        CREATE TABLE IF NOT EXISTS room_amenities (
            room_id TEXT NOT NULL,
            amenity_code TEXT NOT NULL,
            PRIMARY KEY (room_id, amenity_code),
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
            FOREIGN KEY (amenity_code) REFERENCES amenities(code) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS services (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            service_type TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT DEFAULT ''
        );

        -- Готові пакети проживання: умови пакета, послуги, що до нього входять, і дозволені категорії номерів
        CREATE TABLE IF NOT EXISTS service_packages (
            code TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            min_nights INTEGER NOT NULL DEFAULT 1 CHECK (min_nights >= 1)
        );

        CREATE TABLE IF NOT EXISTS package_services (
            package_code TEXT NOT NULL,
            service_id TEXT NOT NULL,
            PRIMARY KEY (package_code, service_id),
            FOREIGN KEY (package_code) REFERENCES service_packages(code) ON DELETE CASCADE,
            FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS package_room_types (
            package_code TEXT NOT NULL,
            room_type TEXT NOT NULL,
            PRIMARY KEY (package_code, room_type),
            FOREIGN KEY (package_code) REFERENCES service_packages(code) ON DELETE CASCADE,
            FOREIGN KEY (room_type) REFERENCES room_types(code) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id TEXT PRIMARY KEY,
            guest_id TEXT NOT NULL,
            room_id TEXT NOT NULL,
            check_in_date TEXT NOT NULL,
            check_out_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'created',
            total_price REAL NOT NULL,
            used_bonus_points REAL DEFAULT 0.0,
            earned_bonus_points REAL DEFAULT 0.0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (guest_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS booking_services (
            booking_id TEXT NOT NULL,
            service_id TEXT NOT NULL,
            price_at_booking REAL NOT NULL,
            PRIMARY KEY (booking_id, service_id),
            FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
            FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE RESTRICT
        );

        -- Сповіщення гостю (лист / SMS) про події бронювання; пише їх NotificationListener (Observer)
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            booking_id TEXT,
            event_type TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            channels TEXT NOT NULL DEFAULT '[]',
            sent_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
        );

        -- Журнал бонусного рахунку: кожне нарахування, списання та повернення з залишком після операції.
        -- Якщо бронювання видалять, запис лишається (booking_id = NULL), щоб баланс зійшовся з історією.
        CREATE TABLE IF NOT EXISTS loyalty_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            booking_id TEXT,
            operation TEXT NOT NULL CHECK (operation IN ('earned', 'spent', 'refunded')),
            points REAL NOT NULL,
            balance_after REAL NOT NULL CHECK (balance_after >= 0),
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL
        );

        -- Індекси для швидкого пошуку та перевірки перетину дат
        CREATE INDEX IF NOT EXISTS idx_rooms_status ON rooms(status);
        CREATE INDEX IF NOT EXISTS idx_rooms_type ON rooms(room_type);
        CREATE INDEX IF NOT EXISTS idx_room_amenities_amenity ON room_amenities(amenity_code);
        CREATE INDEX IF NOT EXISTS idx_bookings_dates ON bookings(room_id, check_in_date, check_out_date);
        CREATE INDEX IF NOT EXISTS idx_bookings_guest ON bookings(guest_id);
        CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, sent_at);
        CREATE INDEX IF NOT EXISTS idx_loyalty_transactions_user ON loyalty_transactions(user_id, created_at);
        """
        with self.connection() as conn:
            conn.executescript(schema_sql)
            self._fill_dictionaries(conn)
            self._migrate(conn)

    @staticmethod
    def _fill_dictionaries(conn: sqlite3.Connection) -> None:
        """Записує довідники room_types і amenities з переліків (нові додаються, назви оновлюються)."""
        from app.domain.models.enums import Amenity, RoomType

        for table, items in (("room_types", list(RoomType)), ("amenities", list(Amenity))):
            conn.executemany(
                f"""
                INSERT INTO {table} (code, name, sort_order) VALUES (?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET name = excluded.name, sort_order = excluded.sort_order;
                """,
                [(item.value, item.label, order) for order, item in enumerate(items, start=1)],
            )

    @staticmethod
    def _migrate(conn: sqlite3.Connection) -> None:
        """Доповнює БД, створену попередніми версіями."""
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users);")}
        if "password_hash" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT NOT NULL DEFAULT '';")

        # Раніше зручності зберігалися JSON-списком у rooms.amenities — переносимо їх у room_amenities
        room_columns = {row[1] for row in conn.execute("PRAGMA table_info(rooms);")}
        moved = conn.execute("SELECT COUNT(*) FROM room_amenities;").fetchone()[0]
        if "amenities" in room_columns and not moved:
            known = {row[0] for row in conn.execute("SELECT code FROM amenities;")}
            for room_id, raw in conn.execute("SELECT id, amenities FROM rooms;").fetchall():
                codes = [c for c in json.loads(raw or "[]") if c in known]
                conn.executemany("INSERT OR IGNORE INTO room_amenities (room_id, amenity_code) VALUES (?, ?);",
                                 [(room_id, c) for c in codes])

    def clear_all(self) -> None:
        """
        Видаляє всі дані з таблиць (схема лишається). Порядок враховує зовнішні ключі.
        Довідники room_types і amenities не чистяться: це частина схеми, а не демо-дані.
        """
        with self.connection() as conn:
            for table in ("loyalty_transactions", "notifications", "sessions", "booking_services", "bookings",
                          "package_room_types", "package_services", "service_packages",
                          "services", "room_amenities", "rooms", "users"):
                conn.execute(f"DELETE FROM {table};")


# Глобальний екземпляр менеджера бази даних
db_manager = DatabaseManager()
