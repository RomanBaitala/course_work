"""
Модульні тести патерну Observer: BookingEventManager та слухачі подій бронювання.
Репозиторії замінено простими заглушками в пам'яті, тому БД не використовується.
"""

from datetime import date, datetime, timedelta
import os
import sys
import unittest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.domain.events import (
    BookingEvent,
    BookingEventListener,
    BookingEventManager,
    BookingEventType,
    LoyaltyBonusListener,
    NotificationListener,
    RoomStatusListener,
)
from app.domain.factories.room_factory import RoomFactoryProvider
from app.domain.models.entities import Booking, User
from app.domain.models.enums import BonusOperation, LoyaltyTier, RoomStatus, RoomType

TODAY = date.today()


class FakeUserRepo:
    def __init__(self, *users):
        self.users = {u.id: u for u in users}

    def get_by_id(self, user_id):
        return self.users.get(user_id)

    def save(self, user):
        self.users[user.id] = user
        return user


class FakeBookingRepo:
    def __init__(self, completed=0):
        self.completed = completed

    def count_completed_by_guest(self, guest_id):
        return self.completed


class MemoryLedger:
    def __init__(self):
        self.entries = []

    def add(self, transaction):
        self.entries.append(transaction)
        return transaction


class FakeRoomRepo:
    def __init__(self):
        self.statuses = {}

    def update_status(self, room_id, status):
        self.statuses[room_id] = status
        return True


class SpyListener(BookingEventListener):
    def __init__(self):
        self.received = []

    def update(self, event):
        self.received.append(event.event_type)


def make_booking(guest=None, used=0.0, earned=0.0) -> Booking:
    guest = guest or User(id="g1", full_name="Гість", email="g@test.ua", phone="+380000000000")
    room = RoomFactoryProvider.create_room(RoomType.STANDARD, "201")
    return Booking(guest=guest, room=room, check_in_date=TODAY, check_out_date=TODAY + timedelta(days=2),
                   total_price=2000.0, used_bonus_points=used, earned_bonus_points=earned)


class TestEventManager(unittest.TestCase):

    def test_listener_receives_only_subscribed_events(self):
        mgr, spy = BookingEventManager(), SpyListener()
        mgr.subscribe(spy, BookingEventType.CANCELLED)
        mgr.notify(BookingEvent(BookingEventType.CREATED, make_booking()))
        mgr.notify(BookingEvent(BookingEventType.CANCELLED, make_booking()))
        self.assertEqual(spy.received, [BookingEventType.CANCELLED])

    def test_wildcard_subscription_and_unsubscribe(self):
        mgr, spy = BookingEventManager(), SpyListener()
        mgr.subscribe(spy)  # на всі події
        mgr.notify(BookingEvent(BookingEventType.CREATED, make_booking()))
        mgr.unsubscribe(spy)
        mgr.notify(BookingEvent(BookingEventType.CONFIRMED, make_booking()))
        self.assertEqual(spy.received, [BookingEventType.CREATED])

    def test_duplicate_subscription_ignored(self):
        mgr, spy = BookingEventManager(), SpyListener()
        mgr.subscribe(spy)
        mgr.subscribe(spy)
        mgr.notify(BookingEvent(BookingEventType.CREATED, make_booking()))
        self.assertEqual(len(spy.received), 1)


class TestListeners(unittest.TestCase):

    def test_notification_sent_by_email_and_sms(self):
        n = NotificationListener()
        n.update(BookingEvent(BookingEventType.CONFIRMED, make_booking()))
        self.assertEqual(len(n.outbox), 1)
        self.assertEqual(n.outbox[0].channels, ["email", "sms"])
        self.assertEqual(n.outbox[0].subject, "Бронювання підтверджено")
        self.assertEqual(n.outbox[0].event_type, "booking_confirmed")

    def test_notification_saved_to_store_with_event_time(self):
        class MemoryStore:
            def __init__(self):
                self.saved = []

            def add(self, notification):
                notification.id = len(self.saved) + 1
                self.saved.append(notification)
                return notification

        store = MemoryStore()
        booking = make_booking()
        moment = datetime(2026, 3, 1, 14, 0)
        NotificationListener(store).update(BookingEvent(BookingEventType.CHECKED_IN, booking, occurred_at=moment))
        self.assertEqual(len(store.saved), 1)
        saved = store.saved[0]
        self.assertEqual((saved.id, saved.user_id, saved.booking_id), (1, booking.guest.id, booking.id))
        self.assertEqual(saved.sent_at, moment)

    def test_cashback_credited_on_check_out(self):
        guest = User(id="g1", bonus_points=100.0)
        listener = LoyaltyBonusListener(FakeUserRepo(guest), FakeBookingRepo(completed=1))
        listener.update(BookingEvent(BookingEventType.CHECKED_OUT, make_booking(guest, earned=60.0)))
        self.assertEqual(guest.bonus_points, 160.0)

    def test_loyalty_tier_upgraded_after_enough_stays(self):
        guest = User(id="g1", loyalty_tier=LoyaltyTier.STANDARD)
        listener = LoyaltyBonusListener(FakeUserRepo(guest), FakeBookingRepo(completed=5))
        listener.update(BookingEvent(BookingEventType.CHECKED_OUT, make_booking(guest)))
        self.assertEqual(guest.loyalty_tier, LoyaltyTier.GOLD)

    def test_loyalty_tier_never_downgraded(self):
        guest = User(id="g1", loyalty_tier=LoyaltyTier.PLATINUM)
        listener = LoyaltyBonusListener(FakeUserRepo(guest), FakeBookingRepo(completed=0))
        listener.update(BookingEvent(BookingEventType.CHECKED_OUT, make_booking(guest)))
        self.assertEqual(guest.loyalty_tier, LoyaltyTier.PLATINUM)

    def test_used_bonuses_refunded_on_cancel(self):
        guest = User(id="g1", bonus_points=50.0)
        listener = LoyaltyBonusListener(FakeUserRepo(guest), FakeBookingRepo())
        listener.update(BookingEvent(BookingEventType.CANCELLED, make_booking(guest, used=200.0)))
        self.assertEqual(guest.bonus_points, 250.0)

    def test_cashback_and_refund_written_to_ledger(self):
        guest, ledger = User(id="g1", bonus_points=100.0), MemoryLedger()
        listener = LoyaltyBonusListener(FakeUserRepo(guest), FakeBookingRepo(), ledger=ledger)
        listener.update(BookingEvent(BookingEventType.CHECKED_OUT, make_booking(guest, earned=60.0)))
        listener.update(BookingEvent(BookingEventType.CANCELLED, make_booking(guest, used=40.0)))
        self.assertEqual([(t.operation, t.points, t.balance_after) for t in ledger.entries],
                         [(BonusOperation.EARNED, 60.0, 160.0), (BonusOperation.REFUNDED, 40.0, 200.0)])

    def test_cancel_without_used_bonuses_not_logged(self):
        guest, ledger = User(id="g1"), MemoryLedger()
        LoyaltyBonusListener(FakeUserRepo(guest), FakeBookingRepo(), ledger=ledger).update(
            BookingEvent(BookingEventType.CANCELLED, make_booking(guest)))
        self.assertEqual(ledger.entries, [])

    def test_room_status_follows_check_in_and_out(self):
        rooms, b = FakeRoomRepo(), make_booking()
        listener = RoomStatusListener(rooms)
        listener.update(BookingEvent(BookingEventType.CHECKED_IN, b))
        self.assertEqual(rooms.statuses[b.room.id], RoomStatus.OCCUPIED)
        listener.update(BookingEvent(BookingEventType.CHECKED_OUT, b))
        self.assertEqual(rooms.statuses[b.room.id], RoomStatus.AVAILABLE)


if __name__ == "__main__":
    unittest.main()
