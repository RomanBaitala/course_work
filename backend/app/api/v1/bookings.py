"""
Endpoints for Hotel Bookings creation, history, and status updates.

Контролер «тонкий»: уся логіка бронювання — у BookingService (app/services/booking_service.py).
"""

import os
import sys
from typing import Annotated, List

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "libs")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import current_user, ensure_owner_or_admin

from app.api.v1.rooms import _entity_to_response as _room_to_response
from app.api.v1.schemas import (
    BookingResponse,
    CreateBookingRequest,
    ExtendBookingRequest,
    QuoteResponse,
    ReceiptLine,
    ServiceResponse,
)
from app.api.v1.users import _user_to_response
from app.domain.models.entities import User
from app.domain.models.enums import UserRole
from app.services.booking_service import BookingError, BookingService, get_booking_service

router = APIRouter(prefix="/bookings", tags=["Bookings"])

CurrentUser = Annotated[User, Depends(current_user)]


def http_error(e: BookingError) -> HTTPException:
    """Перетворює помилку бізнес-правил на HTTP-відповідь з відповідним кодом."""
    return HTTPException(status_code=e.http_status, detail=str(e))


def _booking_to_response(b) -> BookingResponse:
    return BookingResponse(
        id=b.id,
        guest=_user_to_response(b.guest),
        room=_room_to_response(b.room),
        check_in_date=b.check_in_date,
        check_out_date=b.check_out_date,
        nights_count=b.nights_count,
        services=[
            ServiceResponse(
                id=s.id,
                name=s.name,
                service_type=s.service_type.value,
                price=s.price,
                description=s.description,
            )
            for s in b.services
        ],
        status=b.status.value,
        total_price=b.total_price,
        used_bonus_points=b.used_bonus_points,
        earned_bonus_points=b.earned_bonus_points,
        created_at=b.created_at,
        allowed_actions=BookingService.allowed_actions(b),
    )


@router.post("/quote", response_model=QuoteResponse, summary="Розрахувати вартість без бронювання")
def quote_booking(req: CreateBookingRequest, user: CurrentUser):
    """Попередній розрахунок для калькулятора у формі бронювання: чек, тариф, бонуси."""
    try:
        q = get_booking_service().quote(
            user.id, req.room_id, req.check_in_date, req.check_out_date,
            req.service_ids, req.use_bonus_points, req.package_code,
        )
    except BookingError as e:
        raise http_error(e)
    return QuoteResponse(
        nights=q.nights,
        subtotal=q.subtotal,
        tariff=q.tariff,
        price_after_tariff=q.price_after_tariff,
        bonus_used=q.bonus_used,
        total=q.total,
        bonus_to_earn=q.bonus_to_earn,
        receipt=[ReceiptLine(title=t, amount=a) for t, a in q.receipt_lines],
    )


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED, summary="Створити нове бронювання")
def create_booking(req: CreateBookingRequest, user: CurrentUser):
    """
    Створює бронювання: перевірка доступності номера, розрахунок вартості
    (послуги + тариф, який обирає сервер), списання бонусів, сповіщення гостю.
    Кешбек нараховується лише після виселення.
    """
    try:
        booking = get_booking_service().create_booking(
            user.id,
            req.room_id,
            req.check_in_date,
            req.check_out_date,
            req.service_ids,
            req.use_bonus_points,
            req.package_code,
        )
    except BookingError as e:
        raise http_error(e)
    return _booking_to_response(booking)


@router.get("/my", response_model=List[BookingResponse], summary="Мої бронювання (особистий кабінет)")
def get_my_bookings(user: CurrentUser):
    bookings = get_booking_service().bookings.get_by_guest_id(user.id)
    return [_booking_to_response(b) for b in bookings]


@router.get("/{booking_id}", response_model=BookingResponse, summary="Деталі бронювання за ID")
def get_booking(booking_id: str, user: CurrentUser):
    try:
        booking = get_booking_service().get_booking(booking_id)
    except BookingError as e:
        raise http_error(e)
    ensure_owner_or_admin(user, booking.guest.id)
    return _booking_to_response(booking)


def _owner_filter(user: User):
    """Адміністратор може змінювати будь-яке бронювання, клієнт — лише своє."""
    return None if user.role == UserRole.ADMIN else user.id


@router.patch("/{booking_id}/cancel", summary="Скасувати бронювання")
def cancel_booking(booking_id: str, user: CurrentUser):
    """Скасування з поверненням списаних бонусів. Клієнт може скасувати лише своє бронювання."""
    try:
        booking = get_booking_service().cancel_booking(booking_id, _owner_filter(user))
    except BookingError as e:
        raise http_error(e)
    return {
        "message": f"Бронювання '{booking_id}' успішно скасовано.",
        "status": booking.status.value,
        "refunded_bonus_points": booking.used_bonus_points,
    }


@router.patch("/{booking_id}/extend", response_model=BookingResponse, summary="Продовжити проживання")
def extend_booking(booking_id: str, req: ExtendBookingRequest, user: CurrentUser):
    """Переносить дату виїзду на пізнішу, якщо номер вільний, і перераховує вартість."""
    try:
        booking = get_booking_service().extend_booking(booking_id, req.new_check_out_date, _owner_filter(user))
    except BookingError as e:
        raise http_error(e)
    return _booking_to_response(booking)
