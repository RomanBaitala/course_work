"""
Готові пакети проживання готелю.

Пакет — це типовий набір додаткових послуг з умовами (категорії номерів, мінімум ночей).
Конкретні послуги беруться з БД за типом, тому їхні ціни задає адміністратор.
Бронювання за пакетом збирає BookingDirector (див. booking_builder.py).
"""

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Tuple

from app.domain.models.enums import RoomType, ServiceType


@dataclass(frozen=True)
class StayPackage:
    code: str
    title: str
    description: str
    service_types: Tuple[ServiceType, ...]
    room_types: FrozenSet[RoomType]
    min_nights: int = 1


ALL_ROOM_TYPES = frozenset(RoomType)

PACKAGES: Dict[str, StayPackage] = {
    p.code: p
    for p in (
        StayPackage(
            code="romantic",
            title="Романтичний вікенд",
            description="Сніданок щоранку та SPA-програма для двох у номері категорії Стандарт або Люкс.",
            service_types=(ServiceType.MEAL, ServiceType.SPA),
            room_types=frozenset({RoomType.STANDARD, RoomType.DELUXE}),
            min_nights=2,
        ),
        StayPackage(
            code="business",
            title="Бізнес-поїздка",
            description="Сніданок і трансфер з/до вокзалу чи аеропорту — для будь-якого номера.",
            service_types=(ServiceType.MEAL, ServiceType.TRANSFER),
            room_types=ALL_ROOM_TYPES,
        ),
        StayPackage(
            code="vip",
            title="VIP",
            description="Повний набір: сніданок, трансфер, SPA та експрес-хімчистка одягу — лише в Люксі.",
            service_types=(ServiceType.MEAL, ServiceType.TRANSFER, ServiceType.SPA, ServiceType.CLEANING),
            room_types=frozenset({RoomType.DELUXE}),
            min_nights=2,
        ),
    )
}


def list_packages() -> List[StayPackage]:
    return list(PACKAGES.values())
