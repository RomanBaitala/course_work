"""
Тести для REST API системи управління готелем.
Перевіряють роботу обробників запитів, фільтрацію номерів, створення бронювань,
валідацію зайнятості дат та формування адмін-звітів.

Тести працюють з окремою тимчасовою БД, яку перед кожним тестом заново наповнює seed.py,
тому не змінюють робочу hotel.db і не залежать від дня, коли її наповнювали.
"""

from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
import io
import os
import sqlite3
import sys
import tempfile
import unittest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LIBS_DIR = os.path.join(BASE_DIR, "libs")
if LIBS_DIR not in sys.path:
    sys.path.insert(0, LIBS_DIR)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi import HTTPException

from app.api.v1.admin import (
    create_room,
    create_service,
    delete_room,
    delete_service,
    get_all_hotel_bookings,
    get_financial_report,
    get_occupancy_report,
    get_regular_clients_report,
    update_booking_status,
    update_room,
    update_service,
)
from app.api.v1.bookings import (
    cancel_booking,
    create_booking,
    extend_booking,
    get_booking,
    get_my_bookings,
    quote_booking,
)
from app.api.deps import current_user, require_admin
from app.api.v1.auth import login, logout, me, register
from app.api.v1.packages import get_packages
from app.api.v1.users import (
    get_my_loyalty, get_my_profile, get_user_bonus_history, get_user_loyalty, get_user_notifications,
)
from app.api.v1.rooms import get_room_by_id, get_room_dictionaries, get_rooms
from app.api.v1.schemas import (
    LoginRequest,
    RegisterRequest,
    CreateBookingRequest,
    ExtendBookingRequest,
    RoomUpsertRequest,
    ServiceCreateRequest,
    ServiceUpdateRequest,
    UpdateBookingStatusRequest,
)
from app.api.v1.services import get_services
from app.api.v1.users import get_users
from app.database.connection import db_manager
from app.database.seed import seed_database
from app.domain.factories.room_factory import DeluxeRoom, StandardRoom
from app.domain.models.enums import Amenity, BookingStatus, RoomType
from app.repositories import RoomRepository, UserRepository


class TestHotelAPI(unittest.TestCase):
    """Інтеграційні тести функціоналу REST API."""

    @classmethod
    def setUpClass(cls):
        # Перенаправляємо глобальний менеджер БД (його використовують усі репозиторії API)
        # на тимчасовий файл і повертаємо назад після тестів.
        fd, cls.test_db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        cls.original_db_path = db_manager.db_path
        db_manager.db_path = cls.test_db_path

    @classmethod
    def tearDownClass(cls):
        db_manager.db_path = cls.original_db_path
        os.remove(cls.test_db_path)

    def setUp(self):
        with redirect_stdout(io.StringIO()):
            seed_database(db_manager)
        self.room_repo = RoomRepository()
        self.user_repo = UserRepository()
        self.users = get_users()
        self.rooms = get_rooms()
        self.ivan = self.user_repo.get_by_id("usr-client-01")
        self.olena = self.user_repo.get_by_id("usr-client-02")
        self.admin = self.user_repo.get_by_id("usr-admin-01")

    def test_get_rooms_returns_catalog(self):
        rooms = get_rooms()
        self.assertGreaterEqual(len(rooms), 7)
        numbers = [r.room_number for r in rooms]
        self.assertIn("101", numbers)
        self.assertIn("201", numbers)
        self.assertIn("301", numbers)

    def test_filter_rooms_by_type(self):
        deluxe_rooms = get_rooms(room_type=RoomType.DELUXE)
        self.assertGreaterEqual(len(deluxe_rooms), 2)
        for r in deluxe_rooms:
            self.assertEqual(r.room_type, "deluxe")

    def test_filter_rooms_by_price(self):
        budget_rooms = get_rooms(max_price=1000.0)
        for r in budget_rooms:
            self.assertLessEqual(r.base_price_per_night, 1000.0)

    def test_get_room_by_id(self):
        target = self.rooms[0]
        room = get_room_by_id(target.id)
        self.assertEqual(room.id, target.id)
        self.assertEqual(room.room_number, target.room_number)

    def test_get_services_catalog(self):
        services = get_services()
        self.assertGreaterEqual(len(services), 4)
        names = [s.name for s in services]
        self.assertTrue(any("Сніданок" in name for name in names))

    def test_create_booking_successfully(self):
        client = self.users[0]
        # Беремо вільну кімнату на майбутні дати
        free_room = self.room_repo.get_by_number("102")
        today = date.today()
        future_in = today + timedelta(days=40)
        future_out = today + timedelta(days=43)

        services = get_services()
        req = CreateBookingRequest(
            room_id=free_room.id,
            check_in_date=future_in,
            check_out_date=future_out,
            service_ids=[services[0].id],
            use_bonus_points=0.0,
        )

        res = create_booking(req, self.ivan)
        self.assertEqual(res.room.room_number, "102")
        self.assertEqual(res.nights_count, 3)
        self.assertEqual(res.status, "created")
        self.assertGreater(res.total_price, 0)

    def test_create_booking_rejects_overlapping_dates(self):
        client = self.users[0]
        # Кімната 201 вже заброньована на дати (today + 2 до today + 5) через seed.py
        room_201 = self.room_repo.get_by_number("201")
        today = date.today()

        req = CreateBookingRequest(
            room_id=room_201.id,
            check_in_date=today + timedelta(days=3),
            check_out_date=today + timedelta(days=4),
            service_ids=[],
        )

        # Очікуємо конфлікт 409
        with self.assertRaises(HTTPException) as ctx:
            create_booking(req, self.ivan)
        self.assertEqual(ctx.exception.status_code, 409)

    def test_admin_financial_report(self):
        report = get_financial_report()
        self.assertGreaterEqual(report.total_bookings, 2)
        self.assertGreater(report.total_revenue, 0)
        self.assertTrue(len(report.revenue_by_category) > 0)

    def test_admin_occupancy_report(self):
        report = get_occupancy_report()
        self.assertGreaterEqual(report.total_rooms, 7)
        self.assertGreaterEqual(report.available_rooms, 1)
        self.assertEqual(len(report.by_month), 6)
        self.assertGreater(report.period_occupancy_rate, 0)

    def test_admin_regular_clients_report(self):
        report = get_regular_clients_report()
        self.assertGreater(report.regular_clients, 0)
        visits = [c.visits for c in report.clients]
        self.assertEqual(visits, sorted(visits, reverse=True))

    def test_cancel_booking(self):
        # Створюємо нову бронь і потім скасовуємо її
        client = self.users[0]
        room = self.room_repo.get_by_number("101")
        today = date.today()

        req = CreateBookingRequest(
            room_id=room.id,
            check_in_date=today + timedelta(days=60),
            check_out_date=today + timedelta(days=62),
        )
        booking = create_booking(req, self.ivan)

        cancel_res = cancel_booking(booking.id, self.ivan)
        self.assertEqual(cancel_res["status"], "cancelled")

    def test_quote_returns_receipt(self):
        services = get_services()
        req = CreateBookingRequest(
            room_id=self.room_repo.get_by_number("102").id,
            check_in_date=date.today() + timedelta(days=40),
            check_out_date=date.today() + timedelta(days=43),
            service_ids=[services[0].id],
        )
        quote = quote_booking(req, self.ivan)
        self.assertEqual(quote.nights, 3)
        self.assertEqual(len(quote.receipt), 2)
        self.assertGreater(quote.total, 0)
        self.assertTrue(quote.tariff)

    def test_new_booking_exposes_allowed_actions_and_can_be_extended(self):
        today = date.today()
        req = CreateBookingRequest(
            room_id=self.room_repo.get_by_number("101").id,
            check_in_date=today + timedelta(days=70),
            check_out_date=today + timedelta(days=72),
        )
        booking = create_booking(req, self.ivan)
        self.assertIn("confirm", booking.allowed_actions)

        extended = extend_booking(booking.id, ExtendBookingRequest(new_check_out_date=today + timedelta(days=74)), self.ivan)
        self.assertEqual(extended.nights_count, 4)
        self.assertGreater(extended.total_price, booking.total_price)

    def test_admin_cannot_check_in_cancelled_booking(self):
        today = date.today()
        booking = create_booking(CreateBookingRequest(
            room_id=self.room_repo.get_by_number("101").id,
            check_in_date=today + timedelta(days=80),
            check_out_date=today + timedelta(days=81),
        ), self.ivan)
        cancel_booking(booking.id, self.ivan)
        with self.assertRaises(HTTPException) as ctx:
            update_booking_status(booking.id, UpdateBookingStatusRequest(status="checked_in"))
        self.assertEqual(ctx.exception.status_code, 409)

    # ------------------------------------------------- адмін: номери й послуги ---

    def test_room_category_restored_from_db_via_factory(self):
        self.assertIsInstance(self.room_repo.get_by_number("201"), StandardRoom)

    def test_admin_creates_room_with_category_defaults(self):
        room = create_room(RoomUpsertRequest(room_number="401", room_type="deluxe"))
        self.assertEqual(room.base_price_per_night, DeluxeRoom.DEFAULT_PRICE)
        self.assertIn("jacuzzi", room.amenities)
        self.assertIsInstance(self.room_repo.get_by_id(room.id), DeluxeRoom)

    def test_admin_cannot_duplicate_room_number(self):
        with self.assertRaises(HTTPException) as ctx:
            create_room(RoomUpsertRequest(room_number="101", room_type="economy"))
        self.assertEqual(ctx.exception.status_code, 409)

    def test_admin_updates_room_price(self):
        room = self.room_repo.get_by_number("102")
        updated = update_room(room.id, RoomUpsertRequest(
            room_number="102", room_type="economy", base_price_per_night=999.0,
            capacity=room.capacity, description=room.description,
            amenities=[a.value for a in room.amenities], photo_urls=room.photo_urls,
        ))
        self.assertEqual(updated.base_price_per_night, 999.0)
        self.assertEqual(self.room_repo.get_by_number("102").base_price_per_night, 999.0)

    def test_room_with_bookings_cannot_be_deleted(self):
        with self.assertRaises(HTTPException) as ctx:
            delete_room(self.room_repo.get_by_number("201").id)
        self.assertEqual(ctx.exception.status_code, 409)

    def test_new_room_can_be_deleted(self):
        room = create_room(RoomUpsertRequest(room_number="402", room_type="economy"))
        delete_room(room.id)
        self.assertIsNone(self.room_repo.get_by_id(room.id))

    def test_admin_replaces_room_amenities(self):
        room = self.room_repo.get_by_number("102")
        update_room(room.id, RoomUpsertRequest(
            room_number="102", room_type="economy", base_price_per_night=room.base_price_per_night,
            capacity=room.capacity, description=room.description,
            amenities=["wi_fi", "balcony"], photo_urls=room.photo_urls,
        ))
        with db_manager.connection() as conn:
            codes = {r[0] for r in conn.execute(
                "SELECT amenity_code FROM room_amenities WHERE room_id = ?", (room.id,))}
        self.assertEqual(codes, {"wi_fi", "balcony"})

    def test_deleted_room_takes_its_amenities(self):
        room = create_room(RoomUpsertRequest(room_number="403", room_type="deluxe"))
        delete_room(room.id)
        with db_manager.connection() as conn:
            left = conn.execute("SELECT COUNT(*) FROM room_amenities WHERE room_id = ?", (room.id,)).fetchone()[0]
        self.assertEqual(left, 0)

    def test_room_dictionaries_come_from_db(self):
        dictionaries = get_room_dictionaries()
        self.assertEqual([t.code for t in dictionaries.room_types], ["economy", "standard", "deluxe"])
        self.assertEqual(dictionaries.room_types[2].name, "Люкс")
        self.assertEqual({a.code for a in dictionaries.amenities}, {a.value for a in Amenity})

    def test_unknown_amenity_rejected_by_db(self):
        room = self.room_repo.get_by_number("101")
        with self.assertRaises(sqlite3.IntegrityError):
            with db_manager.connection() as conn:
                conn.execute("INSERT INTO room_amenities (room_id, amenity_code) VALUES (?, 'sauna')", (room.id,))

    def test_admin_updates_service_price(self):
        service = get_services()[0]
        updated = update_service(service.id, ServiceUpdateRequest(price=777.0))
        self.assertEqual(updated.price, 777.0)

    def test_admin_creates_service_available_for_booking(self):
        service = create_service(ServiceCreateRequest(
            name="Вечеря в ресторані", service_type="meal", price=420.0, description="Тричі на тиждень"))
        self.assertIn(service.id, {s.id for s in get_services()})
        today = date.today()
        quote = quote_booking(CreateBookingRequest(
            room_id=self.room_repo.get_by_number("101").id,
            check_in_date=today + timedelta(days=150), check_out_date=today + timedelta(days=152),
            service_ids=[service.id],
        ), self.ivan)
        self.assertIn("Вечеря в ресторані", " ".join(line.title for line in quote.receipt))

    def test_admin_edits_service_type_and_name(self):
        service = create_service(ServiceCreateRequest(name="Екскурсія", service_type="excursion", price=300.0))
        updated = update_service(service.id, ServiceUpdateRequest(name="Екскурсія Львовом", service_type="transfer"))
        self.assertEqual((updated.name, updated.service_type), ("Екскурсія Львовом", "transfer"))

    def test_unknown_service_type_rejected(self):
        with self.assertRaises(HTTPException) as ctx:
            create_service(ServiceCreateRequest(name="Сауна", service_type="sauna", price=500.0))
        self.assertEqual(ctx.exception.status_code, 400)

    def test_admin_deletes_unused_service(self):
        service = create_service(ServiceCreateRequest(name="Прокат велосипеда", service_type="excursion", price=200.0))
        delete_service(service.id)
        self.assertNotIn(service.id, {s.id for s in get_services()})

    def test_service_in_package_cannot_be_deleted(self):
        with self.assertRaises(HTTPException) as ctx:
            delete_service("srv-spa-01")
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("пакет", ctx.exception.detail)

    def test_ordered_service_cannot_be_deleted(self):
        with db_manager.connection() as conn:
            conn.execute("DELETE FROM package_services WHERE service_id = 'srv-cleaning-01'")
        with self.assertRaises(HTTPException) as ctx:
            delete_service("srv-cleaning-01")
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("бронюваннях", ctx.exception.detail)

    # ---------------------------------------------------------------- пакети ---

    def test_packages_catalog_with_prices(self):
        packages = {p.code: p for p in get_packages()}
        self.assertEqual(set(packages), {"romantic", "business", "vip"})
        self.assertEqual(len(packages["vip"].services), 4)
        self.assertGreater(packages["romantic"].services_price, 0)

    def test_book_deluxe_by_vip_package(self):
        today = date.today()
        booking = create_booking(CreateBookingRequest(
            room_id=self.room_repo.get_by_number("302").id,
            check_in_date=today + timedelta(days=90),
            check_out_date=today + timedelta(days=93),
            package_code="vip",
        ), self.ivan)
        self.assertEqual(len(booking.services), 4)

    # ------------------------------------------------------ пошук за датами ---

    def test_rooms_filtered_by_dates(self):
        sample = self.booking_repo_dates()
        busy = get_rooms(check_in=sample.check_in_date, check_out=sample.check_out_date)
        self.assertNotIn(sample.room.id, [r.id for r in busy])
        later = get_rooms(check_in=date.today() + timedelta(days=200), check_out=date.today() + timedelta(days=202))
        self.assertIn(sample.room.id, [r.id for r in later])

    def test_rooms_dates_validation(self):
        with self.assertRaises(HTTPException) as ctx:
            get_rooms(check_in=date.today() + timedelta(days=3))
        self.assertEqual(ctx.exception.status_code, 400)
        with self.assertRaises(HTTPException):
            get_rooms(check_in=date.today() + timedelta(days=3), check_out=date.today() + timedelta(days=2))

    def test_rooms_filtered_by_several_amenities(self):
        rooms = get_rooms(amenity=[Amenity.JACUZZI, Amenity.WIFI])
        self.assertTrue(rooms)
        self.assertTrue(all("jacuzzi" in r.amenities and "wi_fi" in r.amenities for r in rooms))

    def booking_repo_dates(self):
        """Підтверджене бронювання з seed (номер 201, сьогодні +2…+5)."""
        from app.repositories import BookingRepository
        return BookingRepository().get_by_id("bk-sample-01")

    # -------------------------------------------------------- кабінет гостя ---

    def test_user_loyalty_card(self):
        loyalty = get_user_loyalty("usr-client-01")
        self.assertEqual(loyalty.loyalty_tier, "gold")
        self.assertEqual(loyalty.discount_percent, 10.0)
        self.assertEqual(loyalty.cashback_percent, 7.0)
        self.assertEqual(loyalty.next_tier, "platinum")
        self.assertGreaterEqual(loyalty.completed_stays, 1)

    def test_user_receives_notification_after_booking(self):
        today = date.today()
        create_booking(CreateBookingRequest(
            room_id=self.room_repo.get_by_number("101").id,
            check_in_date=today + timedelta(days=100),
            check_out_date=today + timedelta(days=101),
        ), self.olena)
        latest = get_user_notifications("usr-client-02", limit=1)[0]
        self.assertEqual(latest.subject, "Бронювання прийнято")
        self.assertEqual(latest.channels, ["email", "sms"])

    def test_seed_creates_notification_history(self):
        notes = get_user_notifications("usr-client-01")
        self.assertGreater(len(notes), 10)
        times = [n.sent_at for n in notes]
        self.assertEqual(times, sorted(times, reverse=True))  # найновіші першими
        self.assertLessEqual(times[0], datetime.now())
        subjects = {n.subject for n in notes}
        self.assertTrue({"Бронювання прийнято", "Бронювання підтверджено", "Дякуємо за візит"} <= subjects)

    def test_seed_bonus_history_matches_balance(self):
        history = get_user_bonus_history("usr-client-01")
        self.assertTrue({"earned", "spent"} <= {t.operation for t in history})
        self.assertEqual(history[0].balance_after, get_my_profile(self.ivan).bonus_points)

    def test_bonus_payment_logged_as_spent(self):
        today = date.today()
        # залишок у сіді залежить від дати запуску, тому задаємо його явно
        self.user_repo.update_bonus_points("usr-client-02", 500.0)
        self.olena = self.user_repo.get_by_id("usr-client-02")
        before = 500.0
        booking = create_booking(CreateBookingRequest(
            room_id=self.room_repo.get_by_number("101").id,
            check_in_date=today + timedelta(days=120),
            check_out_date=today + timedelta(days=122),
            use_bonus_points=100.0,
        ), self.olena)
        latest = get_user_bonus_history("usr-client-02", limit=1)[0]
        self.assertEqual((latest.operation, latest.points, latest.booking_id), ("spent", -100.0, booking.id))
        self.assertEqual(latest.balance_after, round(before - 100.0, 2))

        cancel_booking(booking.id, self.olena)
        refund = get_user_bonus_history("usr-client-02", limit=1)[0]
        self.assertEqual((refund.operation, refund.points, refund.balance_after), ("refunded", 100.0, before))

    # ------------------------------------------------------------ вхід і реєстрація ---

    def test_demo_accounts_can_login(self):
        admin = login(LoginRequest(email="admin@hotel.ua", password="admin12345"))
        self.assertEqual(admin.user.role, "admin")
        client = login(LoginRequest(email="ivan.petrenko@example.ua", password="demo12345"))
        self.assertEqual(client.user.id, "usr-client-01")
        self.assertEqual(current_user(client.token).id, "usr-client-01")

    def test_wrong_password_returns_401(self):
        with self.assertRaises(HTTPException) as ctx:
            login(LoginRequest(email="admin@hotel.ua", password="wrong-password"))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_register_then_me_then_logout(self):
        result = register(RegisterRequest(full_name="Нова Гостя", email="new.guest@example.ua",
                                          password="password1", phone=""))
        self.assertEqual(me(current_user(result.token)).email, "new.guest@example.ua")
        logout(result.token)
        with self.assertRaises(HTTPException) as ctx:
            current_user(result.token)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_register_existing_email_returns_409(self):
        with self.assertRaises(HTTPException) as ctx:
            register(RegisterRequest(full_name="Дубль", email="ivan.petrenko@example.ua", password="password1", phone=""))
        self.assertEqual(ctx.exception.status_code, 409)

    def test_client_is_not_admin(self):
        client = login(LoginRequest(email="ivan.petrenko@example.ua", password="demo12345"))
        with self.assertRaises(HTTPException) as ctx:
            require_admin(current_user(client.token))
        self.assertEqual(ctx.exception.status_code, 403)

    # ------------------------------------------------------- доступ до даних ---

    def _book_for(self, user, days):
        today = date.today()
        return create_booking(CreateBookingRequest(
            room_id=self.room_repo.get_by_number("101").id,
            check_in_date=today + timedelta(days=days),
            check_out_date=today + timedelta(days=days + 1),
        ), user)

    def test_booking_is_created_for_logged_in_user(self):
        booking = self._book_for(self.olena, 110)
        self.assertEqual(booking.guest.id, "usr-client-02")
        self.assertIn(booking.id, [b.id for b in get_my_bookings(self.olena)])
        self.assertNotIn(booking.id, [b.id for b in get_my_bookings(self.ivan)])

    def test_client_cannot_see_or_cancel_foreign_booking(self):
        booking = self._book_for(self.olena, 120)
        with self.assertRaises(HTTPException) as ctx:
            get_booking(booking.id, self.ivan)
        self.assertEqual(ctx.exception.status_code, 403)
        with self.assertRaises(HTTPException) as ctx:
            cancel_booking(booking.id, self.ivan)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_admin_can_cancel_any_booking(self):
        booking = self._book_for(self.olena, 130)
        self.assertEqual(cancel_booking(booking.id, self.admin)["status"], "cancelled")

    def test_my_profile_endpoints(self):
        self.assertEqual(get_my_profile(self.ivan).id, "usr-client-01")
        self.assertEqual(get_my_loyalty(self.ivan).loyalty_tier, "gold")


if __name__ == "__main__":
    unittest.main()
