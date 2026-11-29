"""
Endpoints for ready-made stay packages (romantic, business, VIP).
Склад пакетів береться з БД (service_packages). Бронювання за пакетом: POST /bookings з полем package_code.
"""

from typing import List

from fastapi import APIRouter

from app.api.v1.schemas import PackageResponse, ServiceResponse
from app.domain.pricing.service_decorator import PER_NIGHT_SERVICE_TYPES
from app.repositories import PackageRepository, ServiceRepository

router = APIRouter(prefix="/packages", tags=["Stay Packages"])
service_repo = ServiceRepository()
package_repo = PackageRepository()


@router.get("", response_model=List[PackageResponse], summary="Готові пакети проживання")
def get_packages():
    """Пакети з актуальними цінами послуг; вартість послуг — за мінімальний термін пакета."""
    services_by_id = {s.id: s for s in service_repo.get_all()}

    result = []
    for package in package_repo.get_all():
        services = [services_by_id[i] for i in package.service_ids if i in services_by_id]
        price = sum(
            s.price * (package.min_nights if s.service_type in PER_NIGHT_SERVICE_TYPES else 1)
            for s in services
        )
        result.append(PackageResponse(
            code=package.code,
            title=package.title,
            description=package.description,
            room_types=sorted(t.value for t in package.room_types),
            min_nights=package.min_nights,
            services=[
                ServiceResponse(id=s.id, name=s.name, service_type=s.service_type.value,
                                price=s.price, description=s.description)
                for s in services
            ],
            services_price=round(price, 2),
        ))
    return result
