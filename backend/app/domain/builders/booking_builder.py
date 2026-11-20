"""
Конструктор бронювань (BookingBuilder).

[GoF Pattern: Builder / Породжувальний патерн]
Інкапсулює покроковий процес створення складного об'єкта Booking (бронювання),
забезпечуючи централізовану валідацію дат, доступності номерів, прив'язки гостя та списку додаткових послуг.
Також включає BookingDirector для побудови типових комплексних пакетів проживання
(«Романтичний вікенд», «Бізнес-поїздка», «VIP» — див. packages.py).

Builder відповідає лише за збирання та валідацію об'єкта. Вартість він не рахує:
її визначає модуль ціноутворення (Decorator + Strategy) і передає через set_pricing(),
тож формула ціни існує в одному місці (SRP).
"""

from datetime import date, datetime
from typing import Iterable, List, Optional
import uuid

from app.domain.models.entities import AdditionalService, Booking, Room, User
from app.domain.builders.packages import StayPackage
from app.domain.models.enums import BookingStatus, RoomStatus


class BookingBuildError(ValueError):
    """Помилка валідації параметрів під час побудови об'єкта Booking."""
    pass


class BookingBuilder:
    """
    Будівельник (Builder) для покрокового конструювання об'єкта Booking.
    Надає текучий (Fluent) інтерфейс для зручного виклику методів ланцюжком.
    """

    def __init__(self):
        self.reset()

    def reset(self) -> "BookingBuilder":
        """Скидає внутрішній стан будівельника до початкового."""
        self._id: Optional[str] = None
        self._guest: Optional[User] = None
        self._room: Optional[Room] = None
        self._check_in_date: Optional[date] = None
        self._check_out_date: Optional[date] = None
        self._services: List[AdditionalService] = []
        self._status: BookingStatus = BookingStatus.CREATED
        self._used_bonus_points: float = 0.0
        self._total_price: float = 0.0
        self._earned_bonus_points: float = 0.0
        return self

    def set_id(self, booking_id: str) -> "BookingBuilder":
        """Встановлює унікальний ідентифікатор бронювання (якщо не задано — генерується автоматично)."""
        self._id = booking_id
        return self

    def set_guest(self, guest: User) -> "BookingBuilder":
        """Прив'язує клієнта (гостя), який здійснює бронювання."""
        if not guest:
            raise BookingBuildError("Гість (User) є обов'язковим для створення бронювання.")
        self._guest = guest
        return self

    def set_room(self, room: Room) -> "BookingBuilder":
        """Призначає готельний номер для бронювання з перевіркою його готовності."""
        if not room:
            raise BookingBuildError("Номер (Room) є обов'язковим для створення бронювання.")
        if room.status == RoomStatus.MAINTENANCE:
            raise BookingBuildError(f"Номер {room.room_number} знаходиться на технічному обслуговуванні.")
        self._room = room
        return self

    def set_dates(self, check_in: date, check_out: date) -> "BookingBuilder":
        """Встановлює період проживання та валідує хронологічну послідовність дат."""
        if not check_in or not check_out:
            raise BookingBuildError("Дати заїзду та виїзду мають бути вказані.")
        if check_out <= check_in:
            raise BookingBuildError(
                f"Дата виїзду ({check_out}) повинна бути пізнішою за дату заїзду ({check_in})."
            )
        self._check_in_date = check_in
        self._check_out_date = check_out
        return self

    @property
    def services(self) -> List[AdditionalService]:
        """Послуги, додані на поточний момент (потрібні для розрахунку ціни перед build())."""
        return list(self._services)

    def add_service(self, service: AdditionalService) -> "BookingBuilder":
        """Додає одну додаткову платну послугу (харчування, SPA, трансфер тощо)."""
        if service:
            self._services.append(service)
        return self

    def add_services(self, services: Iterable[AdditionalService]) -> "BookingBuilder":
        """Додає перелік додаткових послуг."""
        for s in services:
            self.add_service(s)
        return self

    def set_status(self, status: BookingStatus) -> "BookingBuilder":
        """Встановлює початковий статус бронювання."""
        self._status = status
        return self

    def apply_bonus_points(self, points: float) -> "BookingBuilder":
        """Фіксує кількість бонусних балів, які гість планує використати для знижки."""
        if points < 0:
            raise BookingBuildError("Кількість бонусних балів не може бути від'ємною.")
        if self._guest and points > self._guest.bonus_points:
            raise BookingBuildError(
                f"У гостя недостатньо бонусів: запитано {points}, наявно {self._guest.bonus_points}"
            )
        self._used_bonus_points = round(points, 2)
        return self

    def set_pricing(self, total_price: float, earned_bonus_points: float = 0.0) -> "BookingBuilder":
        """Фіксує підсумкову вартість і бонуси до нарахування, розраховані модулем ціноутворення."""
        if total_price < 0 or earned_bonus_points < 0:
            raise BookingBuildError("Вартість і бонуси не можуть бути від'ємними.")
        self._total_price = round(total_price, 2)
        self._earned_bonus_points = round(earned_bonus_points, 2)
        return self

    def _validate(self) -> None:
        """Перевіряє повноту та цілісність усіх параметрів перед створенням об'єкта."""
        if self._guest is None:
            raise BookingBuildError("Неможливо створити бронювання без зазначення гостя (guest).")
        if self._room is None:
            raise BookingBuildError("Неможливо створити бронювання без вибору номера (room).")
        if self._check_in_date is None or self._check_out_date is None:
            raise BookingBuildError("Неможливо створити бронювання без вибору періоду проживання.")

    def build(self) -> Booking:
        """
        Завершальний етап побудови: валідує дані та повертає сконструйований об'єкт Booking.
        """
        self._validate()

        booking = Booking(
            id=self._id or str(uuid.uuid4()),
            guest=self._guest,
            room=self._room,
            check_in_date=self._check_in_date,
            check_out_date=self._check_out_date,
            services=list(self._services),
            status=self._status,
            total_price=self._total_price,
            used_bonus_points=self._used_bonus_points,
            earned_bonus_points=self._earned_bonus_points,
            created_at=datetime.now(),
        )

        return booking


class BookingDirector:
    """
    Директор (Director) у класичній схемі патерну Builder GoF.
    Оркеструє кроки конструювання для створення типових готових пакетів бронювання.
    """

    @staticmethod
    def construct_basic_stay(
        builder: BookingBuilder,
        guest: User,
        room: Room,
        check_in: date,
        check_out: date,
    ) -> Booking:
        """Створює базове стандартне бронювання номера без додаткових сервісів."""
        return (
            builder.reset()
            .set_guest(guest)
            .set_room(room)
            .set_dates(check_in, check_out)
            .build()
        )

    @staticmethod
    def construct_package(
        builder: BookingBuilder,
        package: StayPackage,
        guest: User,
        room: Room,
        check_in: date,
        check_out: date,
        available_services: Iterable[AdditionalService],
    ) -> BookingBuilder:
        """
        Налаштовує будівельник під готовий пакет проживання: перевіряє умови пакета
        (категорія номера, мінімум ночей) і додає по одній послузі кожного типу пакета.

        Повертає налаштований builder, а не готове бронювання: вартість рахує
        модуль ціноутворення і передає через set_pricing() перед build().
        """
        if room.room_type not in package.room_types:
            allowed = ", ".join(sorted(t.value for t in package.room_types))
            raise BookingBuildError(f"Пакет «{package.title}» доступний лише для номерів: {allowed}.")
        if (check_out - check_in).days < package.min_nights:
            raise BookingBuildError(f"Пакет «{package.title}» бронюється мінімум на {package.min_nights} ноч.")

        by_type = {}
        for service in available_services:
            by_type.setdefault(service.service_type, service)
        missing = [t.value for t in package.service_types if t not in by_type]
        if missing:
            raise BookingBuildError(f"Для пакета «{package.title}» немає послуг типу: {', '.join(missing)}.")

        return (
            builder.reset()
            .set_guest(guest)
            .set_room(room)
            .set_dates(check_in, check_out)
            .add_services(by_type[t] for t in package.service_types)
        )
