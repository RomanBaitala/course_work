"""
Pydantic DTO (Data Transfer Objects) schemas for FastAPI endpoints.
Ensures strong typing, request validation, and automatic OpenAPI schema generation.
"""

from datetime import date, datetime
from typing import Dict, List, Optional
import os
import sys

# Ensure backend/libs is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "libs")))

from pydantic import BaseModel, Field


# --- Auth Schemas ---

class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, description="Ім'я та прізвище")
    email: str = Field(..., description="Електронна пошта (логін)")
    password: str = Field(..., min_length=8, description="Пароль, щонайменше 8 символів")
    phone: str = Field("", description="Телефон для SMS-сповіщень (необов'язково)")


class LoginRequest(BaseModel):
    email: str
    password: str


# --- Room Schemas ---

class DictionaryItem(BaseModel):
    code: str
    name: str


class RoomDictionariesResponse(BaseModel):
    room_types: List[DictionaryItem]
    amenities: List[DictionaryItem]


class RoomResponse(BaseModel):
    id: str
    room_number: str
    room_type: str
    base_price_per_night: float
    capacity: int
    description: str
    amenities: List[str]
    status: str
    photo_urls: List[str]


class RoomUpsertRequest(BaseModel):
    """Дані номера від адміністратора. Не задані поля заповнюються за правилами категорії (фабрика)."""

    room_number: str = Field(..., description="Номер кімнати, напр. '401'")
    room_type: str = Field(..., description="economy | standard | deluxe")
    base_price_per_night: Optional[float] = Field(None, gt=0, description="Ціна за ніч (за замовчуванням — тариф категорії)")
    capacity: Optional[int] = Field(None, gt=0, description="Кількість місць")
    description: str = ""
    amenities: Optional[List[str]] = Field(None, description="Зручності (за замовчуванням — набір категорії)")
    status: str = Field("available", description="available | occupied | maintenance")
    photo_urls: List[str] = Field(default_factory=list)


# --- Service Schemas ---

class ServiceResponse(BaseModel):
    id: str
    name: str
    service_type: str
    price: float
    description: str


# --- User Schemas ---

class UserResponse(BaseModel):
    id: str
    full_name: str
    email: str
    phone: str
    role: str
    loyalty_tier: str
    bonus_points: float
    created_at: datetime


class ServiceCreateRequest(BaseModel):
    """Нова додаткова послуга. Харчування оплачується за кожну ніч, решта — разово."""

    name: str = Field(..., min_length=2, max_length=150)
    service_type: str = Field(..., description="meal | transfer | spa | cleaning | excursion")
    price: float = Field(..., ge=0)
    description: str = Field("", max_length=500)


class ServiceUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    service_type: Optional[str] = Field(None, description="meal | transfer | spa | cleaning | excursion")
    price: Optional[float] = Field(None, ge=0, description="Нова ціна послуги")
    description: Optional[str] = Field(None, max_length=500)


# --- Booking Schemas ---

class CreateBookingRequest(BaseModel):
    """Гість визначається за токеном сесії, тому guest_id у запиті не передається."""

    room_id: str = Field(..., description="ID номера готелю")
    check_in_date: date = Field(..., description="Дата заїзду (YYYY-MM-DD)")
    check_out_date: date = Field(..., description="Дата виїзду (YYYY-MM-DD)")
    service_ids: List[str] = Field(default_factory=list, description="Список ID додаткових послуг")
    use_bonus_points: float = Field(0.0, ge=0.0, description="Кількість бонусних балів для списання")
    package_code: Optional[str] = Field(None, description="Готовий пакет (romantic, business, vip) — замість service_ids")


class PackageResponse(BaseModel):
    code: str
    title: str
    description: str
    room_types: List[str]
    min_nights: int
    services: List[ServiceResponse]
    services_price: float = Field(..., description="Вартість послуг пакета за мінімальну кількість ночей")


class ReceiptLine(BaseModel):
    title: str
    amount: float


class QuoteResponse(BaseModel):
    nights: int
    subtotal: float = Field(..., description="Проживання + додаткові послуги")
    tariff: str = Field(..., description="Тариф, який обрав сервер")
    price_after_tariff: float
    bonus_used: float
    total: float = Field(..., description="До сплати")
    bonus_to_earn: float = Field(..., description="Бонуси, що нарахуються після виселення")
    receipt: List[ReceiptLine]


class ExtendBookingRequest(BaseModel):
    new_check_out_date: date = Field(..., description="Нова дата виїзду (YYYY-MM-DD)")


class LoyaltyResponse(BaseModel):
    """Стан програми лояльності гостя для особистого кабінету."""

    loyalty_tier: str
    bonus_points: float
    discount_percent: float = Field(..., description="Знижка на проживання за рівнем картки, %")
    cashback_percent: float = Field(..., description="Кешбек бонусами після виселення, %")
    completed_stays: int
    next_tier: Optional[str] = None
    stays_to_next_tier: Optional[int] = None


class NotificationResponse(BaseModel):
    id: int
    booking_id: Optional[str] = None
    event_type: str = Field(..., description="Подія бронювання, напр. booking_confirmed")
    subject: str
    message: str
    channels: List[str] = Field(..., description="Куди надіслано: email, sms")
    sent_at: datetime


class BonusTransactionResponse(BaseModel):
    id: int
    booking_id: Optional[str] = None
    operation: str = Field(..., description="earned — нараховано, spent — списано, refunded — повернено")
    points: float = Field(..., description="Зміна балансу: списання від'ємне")
    balance_after: float
    created_at: datetime


class BookingResponse(BaseModel):
    id: str
    guest: UserResponse
    room: RoomResponse
    check_in_date: date
    check_out_date: date
    nights_count: int
    services: List[ServiceResponse]
    status: str
    total_price: float
    used_bonus_points: float
    earned_bonus_points: float
    created_at: datetime
    allowed_actions: List[str] = Field(default_factory=list, description="Дії, дозволені поточним статусом")


class UpdateBookingStatusRequest(BaseModel):
    status: str = Field(..., description="Новий статус (created, confirmed, checked_in, checked_out, cancelled)")


# --- Admin Report Schemas ---

class MonthlyRevenue(BaseModel):
    month: str = Field(..., description="YYYY-MM")
    revenue: float
    by_category: Dict[str, float] = Field(..., description="Виручка місяця по категоріях номерів")


class CategoryRevenue(BaseModel):
    room_type: str
    bookings_count: int
    revenue: float
    share: float = Field(..., description="Частка у загальній виручці, %")


class FinancialReportResponse(BaseModel):
    period_from: date
    period_to: date
    total_bookings: int
    total_revenue: float
    avg_booking_value: float
    monthly_revenue: List[MonthlyRevenue]
    revenue_by_category: List[CategoryRevenue]


class MonthlyOccupancy(BaseModel):
    month: str
    booked_nights: int
    capacity_nights: int
    occupancy_rate: float


class CategoryOccupancy(BaseModel):
    room_type: str
    rooms: int
    booked_nights: int
    occupancy_rate: float


class RoomOccupancy(BaseModel):
    room_number: str
    room_type: str
    booked_nights: int
    occupancy_rate: float


class OccupancyReportResponse(BaseModel):
    period_from: date
    period_to: date
    total_rooms: int
    available_rooms: int = Field(..., description="Вільні зараз")
    occupied_rooms: int = Field(..., description="Заселені зараз")
    occupancy_rate_percentage: float = Field(..., description="Завантаженість зараз, %")
    period_occupancy_rate: float = Field(..., description="Завантаженість за період (зайняті ночі / усі ночі), %")
    by_month: List[MonthlyOccupancy]
    by_category: List[CategoryOccupancy]
    by_room: List[RoomOccupancy]


class ClientRating(BaseModel):
    rank: int
    guest_id: str
    full_name: str
    email: str
    loyalty_tier: str
    visits: int
    nights: int
    total_spent: float
    avg_check: float
    last_visit: date
    is_regular: bool


class RegularClientsReportResponse(BaseModel):
    min_visits: int
    clients_total: int
    regular_clients: int
    clients: List[ClientRating]


class AuthResponse(BaseModel):
    token: str = Field(..., description="Токен сесії для заголовка Authorization: Bearer <token>")
    user: UserResponse
