"""
Endpoints for Hotel Administration and Analytics Reports.
"""

import os
import sys
from datetime import date
from typing import List, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "libs")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import require_admin

from app.api.v1.bookings import _booking_to_response, http_error
from app.api.v1.rooms import _entity_to_response as _room_to_response
from app.api.v1.schemas import (
    BookingResponse,
    ClientRating,
    FinancialReportResponse,
    OccupancyReportResponse,
    RegularClientsReportResponse,
    RoomResponse,
    RoomUpsertRequest,
    ServiceCreateRequest,
    ServiceResponse,
    ServiceUpdateRequest,
    UpdateBookingStatusRequest,
)
from app.domain.factories.room_factory import RoomFactoryProvider
from app.domain.models.entities import AdditionalService
from app.domain.models.enums import Amenity, BookingStatus, RoomStatus, RoomType, ServiceType
from app.repositories import BookingRepository, RoomRepository, ServiceRepository
from app.services.booking_service import BookingError, get_booking_service
from app.services.report_service import ReportService

# Усі маршрути адмінки доступні лише адміністратору (перевірка на рівні роутера)
router = APIRouter(prefix="/admin", tags=["Admin & Analytics"], dependencies=[Depends(require_admin)])
booking_repo = BookingRepository()
room_repo = RoomRepository()
service_repo = ServiceRepository()
report_service = ReportService(booking_repo, room_repo)


@router.get("/reports/financial", response_model=FinancialReportResponse, summary="Звіт про виручку")
def get_financial_report(date_from: Optional[date] = None, date_to: Optional[date] = None):
    """
    Виручка за період (за замовчуванням — останні 6 місяців): загалом, по місяцях
    та по категоріях номерів. Враховуються підтверджені, поточні та завершені бронювання.
    """
    try:
        return FinancialReportResponse(**report_service.revenue_report(date_from, date_to))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/reports/occupancy", response_model=OccupancyReportResponse, summary="Звіт про завантаженість номерів")
def get_occupancy_report(date_from: Optional[date] = None, date_to: Optional[date] = None):
    """Поточний стан номерів і завантаженість за період: по місяцях, категоріях та номерах (%)."""
    try:
        return OccupancyReportResponse(**report_service.occupancy_report(date_from, date_to))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/reports/clients", response_model=RegularClientsReportResponse, summary="Постійні клієнти")
def get_regular_clients_report(min_visits: int = 3):
    """Рейтинг клієнтів за кількістю візитів і сумою витрат; постійний — від min_visits візитів."""
    report = report_service.regular_clients_report(min_visits)
    report["clients"] = [ClientRating(**c) for c in report["clients"]]
    return RegularClientsReportResponse(**report)


@router.get("/bookings", response_model=List[BookingResponse], summary="Перегляд усіх бронювань готелю")
def get_all_hotel_bookings(
    status: Optional[BookingStatus] = None,
):
    bookings = booking_repo.get_all(status=status)
    return [_booking_to_response(b) for b in bookings]


# Цільовий статус → дія State-машини (повернути бронювання в «created» неможливо)
STATUS_TO_ACTION = {
    BookingStatus.CONFIRMED: "confirm",
    BookingStatus.CHECKED_IN: "check_in",
    BookingStatus.CHECKED_OUT: "check_out",
    BookingStatus.CANCELLED: "cancel",
}


@router.patch("/bookings/{booking_id}/status", summary="Змінити статус бронювання")
def update_booking_status(booking_id: str, req: UpdateBookingStatusRequest):
    """
    Змінює статус через State-машину: недопустимі переходи (напр. заселити скасоване
    бронювання) повертають 409. Статус номера та бонуси оновлюють слухачі подій.
    """
    try:
        new_status = BookingStatus(req.status)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Некоректний статус. Дозволені: {[s.value for s in BookingStatus]}",
        )
    action = STATUS_TO_ACTION.get(new_status)
    if not action:
        raise HTTPException(status_code=400, detail="Повернути бронювання у статус 'created' неможливо.")

    try:
        booking = get_booking_service().change_status(booking_id, action)
    except BookingError as e:
        raise http_error(e)

    return {
        "message": f"Статус бронювання '{booking_id}' оновлено на '{booking.status.value}'.",
        "booking_id": booking_id,
        "status": booking.status.value,
    }


# ------------------------------------------------------- Номерний фонд ---

def _build_room(req: RoomUpsertRequest, room_id: Optional[str] = None):
    """Створює номер через фабрику: незадані поля беруться з правил категорії."""
    try:
        room_type = RoomType(req.room_type)
        status = RoomStatus(req.status)
        amenities = {Amenity(a) for a in req.amenities} if req.amenities is not None else None
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Некоректне значення: {e}")

    extra = {"id": room_id} if room_id else {}
    return RoomFactoryProvider.create_room(
        room_type,
        req.room_number,
        base_price=req.base_price_per_night,
        capacity=req.capacity,
        description=req.description,
        amenities=amenities,
        status=status,
        photo_urls=req.photo_urls or None,
        **extra,
    )


def _ensure_number_is_free(room_number: str, room_id: Optional[str] = None) -> None:
    other = room_repo.get_by_number(room_number)
    if other and other.id != room_id:
        raise HTTPException(status_code=409, detail=f"Номер {room_number} вже існує.")


@router.post("/rooms", response_model=RoomResponse, status_code=201, summary="Додати номер")
def create_room(req: RoomUpsertRequest):
    """Достатньо вказати номер кімнати та категорію — ціну, місткість і зручності підставить фабрика."""
    _ensure_number_is_free(req.room_number)
    return _room_to_response(room_repo.save(_build_room(req)))


@router.put("/rooms/{room_id}", response_model=RoomResponse, summary="Оновити номер (ціна, опис, статус)")
def update_room(room_id: str, req: RoomUpsertRequest):
    if not room_repo.get_by_id(room_id):
        raise HTTPException(status_code=404, detail=f"Номер з ID '{room_id}' не знайдено.")
    _ensure_number_is_free(req.room_number, room_id)
    return _room_to_response(room_repo.save(_build_room(req, room_id)))


@router.delete("/rooms/{room_id}", summary="Видалити номер")
def delete_room(room_id: str):
    """Видалити можна лише номер без бронювань; інакше — 409 (переведіть у maintenance)."""
    try:
        deleted = room_repo.delete(room_id)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Номер з ID '{room_id}' не знайдено.")
    return {"message": "Номер видалено.", "room_id": room_id}


# ------------------------------------------------------------- Послуги ---

def _service_type(value: str) -> ServiceType:
    try:
        return ServiceType(value)
    except ValueError:
        allowed = ", ".join(t.value for t in ServiceType)
        raise HTTPException(status_code=400, detail=f"Невідомий тип послуги '{value}'. Допустимі: {allowed}.")


def _service_to_response(service: AdditionalService) -> ServiceResponse:
    return ServiceResponse(
        id=service.id,
        name=service.name,
        service_type=service.service_type.value,
        price=service.price,
        description=service.description,
    )


@router.post("/services", response_model=ServiceResponse, status_code=201, summary="Додати послугу")
def create_service(req: ServiceCreateRequest):
    """Нова послуга одразу з'являється у формі бронювання на сайті."""
    service = AdditionalService(
        name=req.name.strip(), service_type=_service_type(req.service_type),
        price=req.price, description=req.description.strip(),
    )
    return _service_to_response(service_repo.save(service))


@router.put("/services/{service_id}", response_model=ServiceResponse, summary="Змінити послугу або її ціну")
def update_service(service_id: str, req: ServiceUpdateRequest):
    """Нова ціна діє для нових бронювань і розрахунків; у старих бронюваннях лишається ціна на момент бронювання."""
    service = service_repo.get_by_id(service_id)
    if not service:
        raise HTTPException(status_code=404, detail=f"Послугу з ID '{service_id}' не знайдено.")
    if req.name is not None:
        service.name = req.name.strip()
    if req.service_type is not None:
        service.service_type = _service_type(req.service_type)
    if req.price is not None:
        service.price = req.price
    if req.description is not None:
        service.description = req.description.strip()
    return _service_to_response(service_repo.save(service))


@router.delete("/services/{service_id}", summary="Видалити послугу")
def delete_service(service_id: str):
    """Видалити можна лише послугу, яку ще не замовляли і яка не входить у пакет; інакше — 409."""
    try:
        deleted = service_repo.delete(service_id)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Послугу з ID '{service_id}' не знайдено.")
    return {"message": "Послугу видалено.", "service_id": service_id}
