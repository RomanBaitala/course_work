"""
Готові пакети проживання готелю.

Пакет — це набір конкретних додаткових послуг з умовами: дозволені категорії номерів
і мінімум ночей. Пакети зберігаються в БД (service_packages, package_services,
package_room_types) і читаються через PackageRepository, тож адміністратор змінює їх
без правок коду. Бронювання за пакетом збирає BookingDirector (див. booking_builder.py).
"""

from dataclasses import dataclass
from typing import FrozenSet, Tuple

from app.domain.models.enums import RoomType


@dataclass(frozen=True)
class StayPackage:
    code: str
    title: str
    description: str
    service_ids: Tuple[str, ...]
    room_types: FrozenSet[RoomType]
    min_nights: int = 1
