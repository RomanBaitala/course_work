"""
Endpoints for User Accounts and Profiles.
"""

import os
import sys
from typing import Annotated, List, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "libs")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import current_user, require_admin
from app.domain.models.entities import User

from app.api.v1.schemas import BonusTransactionResponse, LoyaltyResponse, NotificationResponse, UserResponse
from app.domain.events.listeners import LoyaltyBonusListener
from app.repositories import (
    BookingRepository, LoyaltyTransactionRepository, NotificationRepository, UserRepository,
)

router = APIRouter(prefix="/users", tags=["Users & Profiles"])
user_repo = UserRepository()
booking_repo = BookingRepository()


def _get_user_or_404(user_id: str):
    user = user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"Користувача '{user_id}' не знайдено.")
    return user


def _user_to_response(u) -> UserResponse:
    return UserResponse(
        id=u.id,
        full_name=u.full_name,
        email=u.email,
        phone=u.phone,
        role=u.role.value,
        loyalty_tier=u.loyalty_tier.value,
        bonus_points=u.bonus_points,
        created_at=u.created_at,
    )


CurrentUser = Annotated[User, Depends(current_user)]


@router.get("", response_model=List[UserResponse], summary="Список користувачів (лише адміністратор)",
            dependencies=[Depends(require_admin)])
def get_users():
    return [_user_to_response(u) for u in user_repo.get_all()]


@router.get("/me", response_model=UserResponse, summary="Мій профіль")
def get_my_profile(user: CurrentUser):
    # свіжі дані з БД: бонуси могли змінитися після бронювання чи виселення
    return _user_to_response(_get_user_or_404(user.id))


@router.get("/me/loyalty", response_model=LoyaltyResponse, summary="Моя програма лояльності")
def get_my_loyalty(user: CurrentUser):
    return get_user_loyalty(user.id)


@router.get("/me/notifications", response_model=List[NotificationResponse], summary="Мої сповіщення")
def get_my_notifications(user: CurrentUser,
                         limit: Annotated[Optional[int], Query(ge=1, le=100, description="Скільки останніх показати")] = 20):
    return get_user_notifications(user.id, limit)


@router.get("/me/bonus-history", response_model=List[BonusTransactionResponse], summary="Історія моїх бонусів")
def get_my_bonus_history(user: CurrentUser,
                         limit: Annotated[Optional[int], Query(ge=1, le=100, description="Скільки останніх показати")] = 20):
    return get_user_bonus_history(user.id, limit)


@router.get("/{user_id}", response_model=UserResponse, summary="Профіль користувача (лише адміністратор)",
            dependencies=[Depends(require_admin)])
def get_user_by_id(user_id: str):
    return _user_to_response(_get_user_or_404(user_id))


def get_user_loyalty(user_id: str) -> LoyaltyResponse:
    """Рівень картки, знижка, кешбек і скільки завершених проживань лишилось до наступного рівня."""
    user = _get_user_or_404(user_id)
    stays = booking_repo.count_completed_by_guest(user.id)

    tiers = LoyaltyBonusListener.TIER_ORDER
    thresholds = LoyaltyBonusListener.DEFAULT_THRESHOLDS
    current_index = tiers.index(user.loyalty_tier)
    next_tier = tiers[current_index + 1] if current_index + 1 < len(tiers) else None

    return LoyaltyResponse(
        loyalty_tier=user.loyalty_tier.value,
        bonus_points=user.bonus_points,
        discount_percent=round(user.get_discount_rate() * 100, 1),
        cashback_percent=round(user.get_cashback_rate() * 100, 1),
        completed_stays=stays,
        next_tier=next_tier.value if next_tier else None,
        stays_to_next_tier=max(thresholds[next_tier.value] - stays, 0) if next_tier else None,
    )


def get_user_notifications(user_id: str, limit: Optional[int] = None) -> List[NotificationResponse]:
    """
    Листи та SMS, «надіслані» гостю слухачем подій NotificationListener (Observer).
    Слухач зберігає їх у БД, тож історія сповіщень не зникає після перезапуску сервера.
    """
    user = _get_user_or_404(user_id)
    return [
        NotificationResponse(id=n.id, booking_id=n.booking_id, event_type=n.event_type, subject=n.subject,
                             message=n.message, channels=n.channels, sent_at=n.sent_at)
        for n in NotificationRepository().get_by_user(user.id, limit=limit)
    ]


def get_user_bonus_history(user_id: str, limit: Optional[int] = None) -> List[BonusTransactionResponse]:
    """Журнал бонусного рахунку: нарахування кешбеку, списання в оплату, повернення після скасування."""
    user = _get_user_or_404(user_id)
    return [
        BonusTransactionResponse(id=t.id, booking_id=t.booking_id, operation=t.operation.value, points=t.points,
                                 balance_after=t.balance_after, created_at=t.created_at)
        for t in LoyaltyTransactionRepository().get_by_user(user.id, limit=limit)
    ]
