"""
Endpoints for Hotel Rooms catalog and filtering.
"""

import os
import sys
from datetime import date
from typing import Annotated, List, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "libs")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi import APIRouter, HTTPException, Query

from app.api.v1.schemas import DictionaryItem, RoomDictionariesResponse, RoomResponse
from app.domain.models.enums import Amenity, RoomStatus, RoomType
from app.repositories import BookingRepository, RoomRepository

router = APIRouter(prefix="/rooms", tags=["Rooms Catalog"])
room_repo = RoomRepository()
booking_repo = BookingRepository()


def _entity_to_response(r) -> RoomResponse:
    return RoomResponse(
        id=r.id,
        room_number=r.room_number,
        room_type=r.room_type.value,
        base_price_per_night=r.base_price_per_night,
        capacity=r.capacity,
        description=r.description,
        amenities=[a.value for a in r.amenities],
        status=r.status.value,
        photo_urls=r.photo_urls,
    )


@router.get("", response_model=List[RoomResponse], summary="Отримати каталог номерів із фільтрацією")
def get_rooms(
    room_type: Optional[RoomType] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    capacity: Optional[int] = None,
    amenity: Annotated[
        Optional[List[Amenity]], Query(description="Можна кілька: ?amenity=wi_fi&amenity=balcony")
    ] = None,
    only_available: bool = False,
    check_in: Annotated[Optional[date], Query(description="Лише номери, вільні з цієї дати")] = None,
    check_out: Annotated[Optional[date], Query(description="...і до цієї дати (разом з check_in)")] = None,
):
    """
    Повертає перелік номерів, що відповідають критеріям пошуку.
    З датами check_in / check_out повертаються лише номери без бронювань на ці дати
    (номери на обслуговуванні не показуються).
    """
    if (check_in is None) != (check_out is None):
        raise HTTPException(status_code=400, detail="Вкажіть обидві дати: check_in і check_out.")
    if check_in and check_out <= check_in:
        raise HTTPException(status_code=400, detail="Дата виїзду повинна бути пізнішою за дату заїзду.")

    rooms = room_repo.get_all(
        room_type=room_type,
        min_price=min_price,
        max_price=max_price,
        min_capacity=capacity,
        amenities=amenity if isinstance(amenity, list) else ([amenity] if amenity else None),
        only_available=only_available,
    )

    if check_in:
        rooms = [
            r for r in rooms
            if r.status != RoomStatus.MAINTENANCE
            and booking_repo.is_room_available(r.id, check_in, check_out)
        ]
    return [_entity_to_response(r) for r in rooms]


@router.get("/dictionaries", response_model=RoomDictionariesResponse, summary="Довідники категорій і зручностей")
def get_room_dictionaries():
    """Назви категорій номерів і зручностей з довідників room_types та amenities (для фільтрів і карток)."""
    return RoomDictionariesResponse(
        room_types=[DictionaryItem(**item) for item in room_repo.get_room_types()],
        amenities=[DictionaryItem(**item) for item in room_repo.get_amenities()],
    )


@router.get("/{room_id}", response_model=RoomResponse, summary="Деталі конкретного номера за ID")
def get_room_by_id(room_id: str):
    room = room_repo.get_by_id(room_id)
    if not room:
        raise HTTPException(status_code=404, detail=f"Номер з ID '{room_id}' не знайдено.")
    return _entity_to_response(room)
