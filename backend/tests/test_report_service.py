"""
Тести звітів адміністратора на тимчасовій БД з наперед відомими бронюваннями.
"""

from datetime import date
import os
import sys
import tempfile
import unittest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.database.connection import DatabaseManager
from app.domain.factories.room_factory import RoomFactoryProvider
from app.domain.models.entities import Booking, User
from app.domain.models.enums import BookingStatus, RoomType
from app.repositories import BookingRepository, RoomRepository, ServiceRepository, UserRepository
from app.services.report_service import ReportService, add_months, default_period

# Період: жовтень–листопад 2026 (61 ніч)
OCT, NOV, DEC = date(2026, 10, 1), date(2026, 11, 1), date(2026, 12, 1)


class TestReportService(unittest.TestCase):

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        db = DatabaseManager(self.db_path)
        users, rooms, services = UserRepository(db), RoomRepository(db), ServiceRepository(db)
        self.bookings = BookingRepository(db, users, rooms, services)
        self.reports = ReportService(self.bookings, rooms)

        self.ivan = users.save(User(id="ivan", full_name="Іван", email="ivan@test.ua"))
        self.olha = users.save(User(id="olha", full_name="Ольга", email="olha@test.ua"))
        self.economy = rooms.save(RoomFactoryProvider.create_room(RoomType.ECONOMY, "101", base_price=500.0))
        self.deluxe = rooms.save(RoomFactoryProvider.create_room(RoomType.DELUXE, "301", base_price=2000.0))

        self.add("b1", self.ivan, self.economy, date(2026, 10, 10), date(2026, 10, 14), 2000.0)   # 4 ночі
        self.add("b2", self.ivan, self.deluxe, date(2026, 10, 30), date(2026, 11, 2), 6000.0)     # 2 в жовтні + 1 в листопаді
        self.add("b3", self.ivan, self.economy, date(2026, 11, 5), date(2026, 11, 7), 1000.0)
        self.add("b4", self.olha, self.deluxe, date(2026, 11, 20), date(2026, 11, 22), 4000.0)
        # не враховуються: скасоване та ще не підтверджене
        self.add("x1", self.olha, self.economy, date(2026, 11, 10), date(2026, 11, 12), 999.0, BookingStatus.CANCELLED)
        self.add("x2", self.olha, self.economy, date(2026, 11, 15), date(2026, 11, 16), 999.0, BookingStatus.CREATED)

    def tearDown(self):
        os.remove(self.db_path)

    def add(self, bid, guest, room, check_in, check_out, price, status=BookingStatus.CHECKED_OUT):
        self.bookings.create(Booking(id=bid, guest=guest, room=room, check_in_date=check_in,
                                     check_out_date=check_out, status=status, total_price=price))

    # ------------------------------------------------------------------------

    def test_default_period_is_last_six_months(self):
        start, end = default_period(date(2026, 11, 20))
        self.assertEqual((start, end), (date(2026, 6, 1), date(2026, 12, 1)))
        self.assertEqual(add_months(date(2026, 12, 1), 1), date(2027, 1, 1))

    def test_revenue_by_month_and_category(self):
        r = self.reports.revenue_report(OCT, DEC)
        self.assertEqual(r["total_revenue"], 13000.0)       # скасоване й нове не враховані
        self.assertEqual(r["total_bookings"], 4)
        october, november = r["monthly_revenue"]
        self.assertEqual(october["revenue"], 8000.0)         # за місяцем заїзду
        self.assertEqual(october["by_category"]["deluxe"], 6000.0)
        self.assertEqual(november["revenue"], 5000.0)
        deluxe = next(c for c in r["revenue_by_category"] if c["room_type"] == "deluxe")
        self.assertEqual(deluxe["revenue"], 10000.0)
        self.assertEqual(deluxe["share"], round(10000 / 13000 * 100, 1))

    def test_occupancy_counts_nights_inside_period(self):
        r = self.reports.occupancy_report(OCT, DEC)
        # 4 + 3 + 2 + 2 = 11 зайнятих ночей з 2 номери × 61 ніч
        self.assertEqual(r["period_occupancy_rate"], round(11 / 122 * 100, 1))
        october, november = r["by_month"]
        self.assertEqual(october["booked_nights"], 6)        # b1: 4, b2: 2
        self.assertEqual(november["booked_nights"], 5)       # b2: 1, b3: 2, b4: 2
        deluxe = next(c for c in r["by_category"] if c["room_type"] == "deluxe")
        self.assertEqual(deluxe["booked_nights"], 5)

    def test_booking_crossing_period_border_is_cut(self):
        r = self.reports.occupancy_report(NOV, DEC)
        room_301 = next(i for i in r["by_room"] if i["room_number"] == "301")
        self.assertEqual(room_301["booked_nights"], 3)       # b2: лише 1 ніч у листопаді + b4: 2

    def test_regular_clients_ranking(self):
        r = self.reports.regular_clients_report(min_visits=3)
        top = r["clients"][0]
        self.assertEqual((top["guest_id"], top["visits"], top["total_spent"]), ("ivan", 3, 9000.0))
        self.assertTrue(top["is_regular"])
        self.assertEqual(r["regular_clients"], 1)
        self.assertEqual(r["clients"][1]["visits"], 1)       # Ольга: скасоване/нове не рахуються

    def test_invalid_period(self):
        with self.assertRaises(ValueError):
            self.reports.revenue_report(DEC, OCT)


if __name__ == "__main__":
    unittest.main()
