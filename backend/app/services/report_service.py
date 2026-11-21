"""
Аналітичні звіти для адміністрації готелю.

Три звіти:
  • завантаженість номерного фонду за період (загалом, по місяцях, категоріях і номерах);
  • виручка по місяцях і категоріях номерів;
  • постійні клієнти — рейтинг за кількістю візитів і сумою витрат.

Враховуються лише бронювання, які готель реально обслуговує: підтверджені, заселені
та завершені. Нові (ще не підтверджені) та скасовані у звіти не потрапляють.
Виручка відноситься до місяця заїзду.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from app.domain.models.enums import RoomType

COUNTED_STATUSES = {"confirmed", "checked_in", "checked_out"}
ROOM_TYPES = [t.value for t in RoomType]  # порядок категорій у звітах: економ, стандарт, люкс


def month_start(d: date) -> date:
    return d.replace(day=1)


def add_months(d: date, months: int) -> date:
    years, month_index = divmod(d.month - 1 + months, 12)
    return date(d.year + years, month_index + 1, 1)


def default_period(today: Optional[date] = None) -> Tuple[date, date]:
    """Останні 6 місяців, включно з поточним: [перше число 5 міс. тому; перше число наступного)."""
    current = month_start(today or date.today())
    return add_months(current, -5), add_months(current, 1)


class ReportService:

    def __init__(self, booking_repo, room_repo):
        self.bookings = booking_repo
        self.rooms = room_repo

    # ---------------------------------------------------------- допоміжне ---

    @staticmethod
    def _period(date_from: Optional[date], date_to: Optional[date]) -> Tuple[date, date]:
        default_from, default_to = default_period()
        date_from, date_to = date_from or default_from, date_to or default_to
        if date_to <= date_from:
            raise ValueError("Кінець періоду має бути пізнішим за початок.")
        return date_from, date_to

    def _rows(self, date_from: Optional[date] = None, date_to: Optional[date] = None) -> List[Dict[str, Any]]:
        return [r for r in self.bookings.fetch_report_rows(date_from, date_to) if r["status"] in COUNTED_STATUSES]

    @staticmethod
    def _months(date_from: date, date_to: date) -> List[Tuple[date, date]]:
        """Місяці періоду як пари [початок; кінець), обрізані межами періоду."""
        result, cursor = [], month_start(date_from)
        while cursor < date_to:
            nxt = add_months(cursor, 1)
            result.append((max(cursor, date_from), min(nxt, date_to)))
            cursor = nxt
        return result

    @staticmethod
    def _nights_within(row: Dict[str, Any], start: date, end: date) -> int:
        """Кількість ночей бронювання, що потрапляють у [start; end)."""
        a = max(date.fromisoformat(row["check_in_date"]), start)
        b = min(date.fromisoformat(row["check_out_date"]), end)
        return max(0, (b - a).days)

    @staticmethod
    def _rate(part: float, whole: float) -> float:
        return round(part / whole * 100, 1) if whole else 0.0

    # ------------------------------------------------------ завантаженість ---

    def occupancy_report(self, date_from: Optional[date] = None, date_to: Optional[date] = None) -> Dict[str, Any]:
        date_from, date_to = self._period(date_from, date_to)
        rooms = self.rooms.get_all()
        rows = self._rows(date_from, date_to)
        period_nights = (date_to - date_from).days

        by_room = {
            r.id: {"room_number": r.room_number, "room_type": r.room_type.value, "booked_nights": 0}
            for r in rooms
        }
        for row in rows:
            if row["room_id"] in by_room:
                by_room[row["room_id"]]["booked_nights"] += self._nights_within(row, date_from, date_to)
        for item in by_room.values():
            item["occupancy_rate"] = self._rate(item["booked_nights"], period_nights)

        by_category = []
        for room_type in ROOM_TYPES:
            items = [i for i in by_room.values() if i["room_type"] == room_type]
            if items:
                booked = sum(i["booked_nights"] for i in items)
                by_category.append({
                    "room_type": room_type,
                    "rooms": len(items),
                    "booked_nights": booked,
                    "occupancy_rate": self._rate(booked, len(items) * period_nights),
                })

        by_month = []
        for start, end in self._months(date_from, date_to):
            capacity = len(rooms) * (end - start).days
            booked = sum(self._nights_within(r, start, end) for r in rows)
            by_month.append({
                "month": start.strftime("%Y-%m"),
                "booked_nights": booked,
                "capacity_nights": capacity,
                "occupancy_rate": self._rate(booked, capacity),
            })

        total_booked = sum(i["booked_nights"] for i in by_room.values())
        occupied_now = sum(1 for r in rooms if r.status.value == "occupied")
        return {
            "period_from": date_from,
            "period_to": date_to,
            "total_rooms": len(rooms),
            "occupied_rooms": occupied_now,
            "available_rooms": sum(1 for r in rooms if r.status.value == "available"),
            "occupancy_rate_percentage": self._rate(occupied_now, len(rooms)),
            "period_occupancy_rate": self._rate(total_booked, len(rooms) * period_nights),
            "by_month": by_month,
            "by_category": by_category,
            "by_room": sorted(by_room.values(), key=lambda i: i["room_number"]),
        }

    # -------------------------------------------------------------- виручка ---

    def revenue_report(self, date_from: Optional[date] = None, date_to: Optional[date] = None) -> Dict[str, Any]:
        date_from, date_to = self._period(date_from, date_to)
        # виручка — за місяцем заїзду, тож беремо бронювання із заїздом у межах періоду
        rows = [r for r in self._rows(date_from, date_to)
                if date_from <= date.fromisoformat(r["check_in_date"]) < date_to]

        months = [start.strftime("%Y-%m") for start, _ in self._months(date_from, date_to)]
        matrix = {m: defaultdict(float) for m in months}
        by_type: Dict[str, Dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "bookings": 0})
        for r in rows:
            matrix[r["check_in_date"][:7]][r["room_type"]] += r["total_price"]
            by_type[r["room_type"]]["revenue"] += r["total_price"]
            by_type[r["room_type"]]["bookings"] += 1

        total = round(sum(r["total_price"] for r in rows), 2)
        return {
            "period_from": date_from,
            "period_to": date_to,
            "total_bookings": len(rows),
            "total_revenue": total,
            "avg_booking_value": round(total / len(rows), 2) if rows else 0.0,
            "monthly_revenue": [
                {
                    "month": m,
                    "revenue": round(sum(matrix[m].values()), 2),
                    "by_category": {t: round(matrix[m].get(t, 0.0), 2) for t in ROOM_TYPES},
                }
                for m in months
            ],
            "revenue_by_category": [
                {
                    "room_type": t,
                    "bookings_count": int(by_type[t]["bookings"]),
                    "revenue": round(by_type[t]["revenue"], 2),
                    "share": self._rate(by_type[t]["revenue"], total),
                }
                for t in ROOM_TYPES if t in by_type
            ],
        }

    # ---------------------------------------------------- постійні клієнти ---

    def regular_clients_report(self, min_visits: int = 3) -> Dict[str, Any]:
        """Рейтинг клієнтів за всю історію: спершу кількість візитів, потім сума витрат."""
        clients: Dict[str, Dict[str, Any]] = {}
        for r in self._rows():
            c = clients.setdefault(r["guest_id"], {
                "guest_id": r["guest_id"],
                "full_name": r["full_name"],
                "email": r["email"],
                "loyalty_tier": r["loyalty_tier"],
                "visits": 0,
                "nights": 0,
                "total_spent": 0.0,
                "last_visit": r["check_in_date"],
            })
            c["visits"] += 1
            c["nights"] += (date.fromisoformat(r["check_out_date"]) - date.fromisoformat(r["check_in_date"])).days
            c["total_spent"] = round(c["total_spent"] + r["total_price"], 2)
            c["last_visit"] = max(c["last_visit"], r["check_in_date"])

        ranking = sorted(clients.values(), key=lambda c: (c["visits"], c["total_spent"]), reverse=True)
        for rank, c in enumerate(ranking, 1):
            c["rank"] = rank
            c["avg_check"] = round(c["total_spent"] / c["visits"], 2)
            c["is_regular"] = c["visits"] >= min_visits
            c["last_visit"] = date.fromisoformat(c["last_visit"])
        return {
            "min_visits": min_visits,
            "clients_total": len(ranking),
            "regular_clients": sum(1 for c in ranking if c["is_regular"]),
            "clients": ranking,
        }
