"""
Endpoints for User Accounts and Profiles.
"""

import os
import sys
from typing import List

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "libs")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi import APIRouter, HTTPException

from app.api.v1.schemas import LoyaltyResponse, NotificationResponse, UserResponse
from app.domain.events.listeners import LoyaltyBonusListener
from app.repositories import BookingRepository, UserRepository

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


@router.get("", response_model=List[UserResponse], summary="Отримати список користувачів")
def get_users():
    return [_user_to_response(u) for u in user_repo.get_all()]


@router.get("/{user_id}", response_model=UserResponse, summary="Отримати профіль користувача")
def get_user_by_id(user_id: str):
    user = user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"Користувача '{user_id}' не знайдено.")
    return _user_to_response(user)


@router.get("/{user_id}/loyalty", response_model=LoyaltyResponse, summary="Програма лояльності гостя")
def get_user_loyalty(user_id: str):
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


@router.get("/{user_id}/notifications", response_model=List[NotificationResponse], summary="Сповіщення гостя")
def get_user_notifications(user_id: str):
    """
    Листи та SMS, «надіслані» гостю слухачем подій NotificationListener (Observer).
    Сповіщення зберігаються в пам'яті сервера, тож після перезапуску список порожній.
    """
    from app.services.booking_service import get_booking_service

    user = _get_user_or_404(user_id)
    addresses = {user.email, user.phone} - {""}
    outbox = get_booking_service().notifier.outbox
    return [
        NotificationResponse(channel=n.channel, recipient=n.recipient, subject=n.subject,
                             message=n.message, sent_at=n.sent_at)
        for n in reversed(outbox) if n.recipient in addresses
    ]
