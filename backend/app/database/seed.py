"""
Скрипт початкового наповнення бази даних (Seed Data).
Створює початковий номерний фонд (економ, стандарт, люкс), додаткові сервіси,
тестових користувачів (клієнтів та адміністратора) і зразки бронювань.
"""

from datetime import date, datetime, time, timedelta
import os
import random
import sys

# Додаємо корінь backend у sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from app.core.security import hash_password
from app.database.connection import DatabaseManager, db_manager
from app.domain.builders.packages import StayPackage
from app.domain.factories.room_factory import RoomFactoryProvider
from app.domain.models.entities import AdditionalService, Booking, User
from app.domain.models.enums import (
    Amenity,
    BookingStatus,
    LoyaltyTier,
    RoomStatus,
    RoomType,
    ServiceType,
    UserRole,
)
from app.repositories import (
    BookingRepository,
    PackageRepository,
    RoomRepository,
    ServiceRepository,
    UserRepository,
)


def seed_database(manager: DatabaseManager = db_manager):
    """
    Наповнює базу даних демонстраційними записами.
    Скрипт можна запускати повторно: перед наповненням усі дані видаляються,
    а дати бронювань рахуються від поточного дня.
    """
    print("Ініціалізація схеми бази даних...")
    manager.init_db()
    manager.clear_all()

    room_repo = RoomRepository(manager)
    user_repo = UserRepository(manager)
    service_repo = ServiceRepository(manager)
    booking_repo = BookingRepository(manager, user_repo, room_repo, service_repo)

    # 1. Створюємо користувачів
    print("Створення користувачів...")
    admin = User(
        id="usr-admin-01",
        full_name="Олександр Петренко (Головний адміністратор)",
        email="admin@hotel.ua",
        phone="+380322001122",
        role=UserRole.ADMIN,
        loyalty_tier=LoyaltyTier.PLATINUM,
        bonus_points=0.0,
    )
    client_1 = User(
        id="usr-client-01",
        full_name="Іван Петренко",
        email="ivan.petrenko@example.ua",
        phone="+380501234567",
        role=UserRole.CLIENT,
        loyalty_tier=LoyaltyTier.GOLD,
        bonus_points=450.0,
    )
    client_2 = User(
        id="usr-client-02",
        full_name="Олена Коваленко",
        email="olena.kovalenko@example.ua",
        phone="+380679876543",
        role=UserRole.CLIENT,
        loyalty_tier=LoyaltyTier.PLATINUM,
        bonus_points=1200.0,
    )
    user_repo.save(admin)
    user_repo.save(client_1)
    user_repo.save(client_2)

    # 2. Створюємо додаткові сервіси
    print("Створення додаткових послуг...")
    services = [
        AdditionalService(
            id="srv-meal-01",
            name="Сніданок «Шведський стіл»",
            service_type=ServiceType.MEAL,
            price=250.0,
            description="Щоденний багатий сніданок з гарячими стравами, випічкою та натуральною кавою.",
        ),
        AdditionalService(
            id="srv-transfer-01",
            name="VIP Трансфер (Аеропорт / Вокзал)",
            service_type=ServiceType.TRANSFER,
            price=500.0,
            description="Комфортабельний трансфер бізнес-класу з водієм безпосередньо до готелю.",
        ),
        AdditionalService(
            id="srv-spa-01",
            name="Безлімітний SPA & Wellness",
            service_type=ServiceType.SPA,
            price=700.0,
            description="Доступ до сауни, джакузі, басейну з підігрівом та зони релаксації.",
        ),
        AdditionalService(
            id="srv-cleaning-01",
            name="Експрес-хімчистка та прасування",
            service_type=ServiceType.CLEANING,
            price=350.0,
            description="Швидкий догляд за одягом гостя протягом 3 годин.",
        ),
    ]
    for s in services:
        service_repo.save(s)

    # 2a. Готові пакети проживання (склад і умови зберігаються в БД)
    package_repo = PackageRepository(manager)
    for package in (
        StayPackage(
            code="romantic",
            title="Романтичний вікенд",
            description="Сніданок щоранку та SPA-програма для двох у номері категорії Стандарт або Люкс.",
            service_ids=("srv-meal-01", "srv-spa-01"),
            room_types=frozenset({RoomType.STANDARD, RoomType.DELUXE}),
            min_nights=2,
        ),
        StayPackage(
            code="business",
            title="Бізнес-поїздка",
            description="Сніданок і трансфер з/до вокзалу чи аеропорту — для будь-якого номера.",
            service_ids=("srv-meal-01", "srv-transfer-01"),
            room_types=frozenset(RoomType),
        ),
        StayPackage(
            code="vip",
            title="VIP",
            description="Повний набір: сніданок, трансфер, SPA та експрес-хімчистка одягу — лише в Люксі.",
            service_ids=("srv-meal-01", "srv-transfer-01", "srv-spa-01", "srv-cleaning-01"),
            room_types=frozenset({RoomType.DELUXE}),
            min_nights=2,
        ),
    ):
        package_repo.save(package)

    # 3. Створюємо номерний фонд через фабрику
    print("Створення номерного фонду...")
    rooms_data = [
        # Економ номери
        (
            RoomType.ECONOMY,
            "101",
            650.0,
            1,
            "Компактний одномісний номер економ-класу з робочим куточком та Wi-Fi.",
            {Amenity.WIFI, Amenity.TV},
            [
                "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?w=600",
                "https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=600",
                "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14?w=600",
            ],
        ),
        (
            RoomType.ECONOMY,
            "102",
            800.0,
            2,
            "Двомісний економ-номер з роздільними ліжками та смарт-телевізором.",
            {Amenity.WIFI, Amenity.TV, Amenity.WORK_DESK},
            [
                "https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?w=600",
                "https://images.unsplash.com/photo-1629140727571-9b5c6f6267b4?w=600",
                "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?w=600",
                "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14?w=600",
            ],
        ),
        # Стандарт номери
        (
            RoomType.STANDARD,
            "201",
            1200.0,
            2,
            "Класичний двомісний номер із великим двоспальним ліжком, кондиціонером і сейфом.",
            {Amenity.WIFI, Amenity.TV, Amenity.AIR_CONDITIONING, Amenity.SAFE, Amenity.CITY_VIEW},
            [
                "https://images.unsplash.com/photo-1618773928121-c32242e63f39?w=600",
                "https://images.unsplash.com/photo-1540518614846-7eded433c457?w=600",
                "https://images.unsplash.com/photo-1591088398332-8a7791972843?w=600",
                "https://images.unsplash.com/photo-1584622650111-993a426fbf0a?w=600",
            ],
        ),
        (
            RoomType.STANDARD,
            "202",
            1350.0,
            3,
            "Сімейний тримісний номер з кондиціонером, робочою зоною та видом на місто.",
            {Amenity.WIFI, Amenity.TV, Amenity.AIR_CONDITIONING, Amenity.SAFE, Amenity.WORK_DESK, Amenity.CITY_VIEW},
            [
                "https://images.unsplash.com/photo-1590490360182-c33d57733427?w=600",
                "https://images.unsplash.com/photo-1595576508898-0ad5c879a061?w=600",
                "https://images.unsplash.com/photo-1560185007-cde436f6a4d0?w=600",
                "https://images.unsplash.com/photo-1620626011761-996317b8d101?w=600",
            ],
        ),
        (
            RoomType.STANDARD,
            "203",
            1250.0,
            2,
            "Затишний стандарт на другому поверсі з панорамними вікнами.",
            {Amenity.WIFI, Amenity.TV, Amenity.AIR_CONDITIONING, Amenity.SAFE, Amenity.CITY_VIEW},
            [
                "https://images.unsplash.com/photo-1566665797739-1674de7a421a?w=600",
                "https://images.unsplash.com/photo-1631049035182-249067d7618e?w=600",
                "https://images.unsplash.com/photo-1615874959474-d609969a20ed?w=600",
                "https://images.unsplash.com/photo-1584622650111-993a426fbf0a?w=600",
            ],
        ),
        # Люкс номери
        (
            RoomType.DELUXE,
            "301",
            2500.0,
            3,
            "Люкс-апартаменти з балконом, персональним джакузі, міні-баром та чудовим видом на гори.",
            {Amenity.WIFI, Amenity.TV, Amenity.AIR_CONDITIONING, Amenity.SAFE, Amenity.BALCONY, Amenity.MINI_BAR, Amenity.JACUZZI, Amenity.MOUNTAIN_VIEW},
            [
                "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?w=600",
                "https://images.unsplash.com/photo-1611892440504-42a792e24d32?w=600",
                "https://images.unsplash.com/photo-1596394516093-501ba68a0ba6?w=600",
                "https://images.unsplash.com/photo-1616594039964-ae9021a400a0?w=600",
                "https://images.unsplash.com/photo-1507652313519-d4e9174996dd?w=600",
            ],
        ),
        (
            RoomType.DELUXE,
            "302",
            2800.0,
            4,
            "Президентський двокімнатний люкс із терасою, дизайнерським інтер'єром та гідромасажем.",
            {Amenity.WIFI, Amenity.TV, Amenity.AIR_CONDITIONING, Amenity.SAFE, Amenity.BALCONY, Amenity.MINI_BAR, Amenity.JACUZZI, Amenity.MOUNTAIN_VIEW, Amenity.WORK_DESK},
            [
                "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?w=600",
                "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?w=600",
                "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=600",
                "https://images.unsplash.com/photo-1564078516393-cf04bd966897?w=600",
                "https://images.unsplash.com/photo-1620626011761-996317b8d101?w=600",
            ],
        ),
    ]

    saved_rooms = []
    for r_type, number, price, capacity, desc, amenities, photos in rooms_data:
        room = RoomFactoryProvider.create_room(
            room_type=r_type,
            room_number=number,
            base_price=price,
            capacity=capacity,
            description=desc,
            amenities=amenities,
            photo_urls=photos,
        )
        saved_rooms.append(room_repo.save(room))

    # 4. Створюємо зразки бронювань
    print("Створення зразків бронювань...")
    today = date.today()
    booking_1 = Booking(
        id="bk-sample-01",
        guest=client_1,
        room=saved_rooms[2],  # Номер 201
        check_in_date=today + timedelta(days=2),
        check_out_date=today + timedelta(days=5),
        services=[services[0], services[2]],  # сніданок + SPA
        status=BookingStatus.CONFIRMED,
        total_price=5250.0,
        used_bonus_points=50.0,
        created_at=datetime.now() - timedelta(days=1),
    )
    booking_2 = Booking(
        id="bk-sample-02",
        guest=client_2,
        room=saved_rooms[5],  # Люкс 301
        check_in_date=today + timedelta(days=7),
        check_out_date=today + timedelta(days=11),
        services=[services[0], services[1], services[2]],
        status=BookingStatus.CREATED,
        total_price=11200.0,
        used_bonus_points=200.0,
        created_at=datetime.now(),
    )
    booking_repo.create(booking_1)
    booking_repo.create(booking_2)

    # 5. Історія проживань за ~6 місяців — щоб звіти та графіки адміністратора мали дані
    history_count = _seed_history(
        manager, room_repo, user_repo, booking_repo, saved_rooms, services,
        guests=[client_1, client_2] + _seed_extra_guests(user_repo) + _seed_one_time_guests(user_repo),
        reserved=[booking_1, booking_2],
    )
    print(f"Створено {history_count + 2} бронювань.")

    # 6. Рівні карток відповідають історії: стільки завершених проживань, скільки в демо-даних
    _sync_loyalty_tiers(user_repo, booking_repo)

    # 7. Журнал бонусів: нарахування, списання й повернення за історією; баланс дорівнює сумі журналу
    print(f"Створено {_seed_bonus_ledger(manager, user_repo, booking_repo)} операцій з бонусами.")

    # 8. Сповіщення гостям про події цих бронювань
    print(f"Створено {_seed_notifications(manager, booking_repo)} сповіщень.")

    # 9. Паролі демо-акаунтів
    _set_demo_passwords(user_repo)
    print(f"Вхід адміністратора: admin@hotel.ua / {DEMO_ADMIN_PASSWORD}; клієнтів: <їхня пошта> / {DEMO_CLIENT_PASSWORD}")

    print("✅ Базу даних успішно ініціалізовано та наповнено початковими даними!")


# Демо-паролі для входу (див. README). Хеші рахуються один раз на процес — PBKDF2 навмисно повільний.
DEMO_ADMIN_PASSWORD = "admin12345"
DEMO_CLIENT_PASSWORD = "demo12345"
_hash_cache = {}


def _demo_hash(password: str) -> str:
    if password not in _hash_cache:
        _hash_cache[password] = hash_password(password)
    return _hash_cache[password]


def _set_demo_passwords(user_repo) -> None:
    for user in user_repo.get_all():
        password = DEMO_ADMIN_PASSWORD if user.role == UserRole.ADMIN else DEMO_CLIENT_PASSWORD
        user_repo.set_password_hash(user.id, _demo_hash(password))


# Постійні клієнти (повертаються кілька разів за пів року). Останнє число — вага вибору гостя.
EXTRA_GUESTS = [
    ("usr-client-03", "Андрій Мельник", "andrii.melnyk@example.ua", LoyaltyTier.SILVER, 180.0, 0.5),
    ("usr-client-04", "Наталія Бондар", "nataliia.bondar@example.ua", LoyaltyTier.STANDARD, 60.0, 0.8),
    ("usr-client-05", "Сергій Ткаченко", "serhii.tkachenko@example.ua", LoyaltyTier.GOLD, 520.0, 0.9),
    ("usr-client-06", "Ірина Шевчук", "iryna.shevchuk@example.ua", LoyaltyTier.STANDARD, 0.0, 0.6),
    ("usr-client-07", "Оксана Кравець", "oksana.kravets@example.ua", LoyaltyTier.STANDARD, 0.0, 0.3),
    ("usr-client-08", "Дмитро Лисенко", "dmytro.lysenko@example.ua", LoyaltyTier.STANDARD, 0.0, 0.3),
    ("usr-client-09", "Юлія Мороз", "yuliia.moroz@example.ua", LoyaltyTier.STANDARD, 0.0, 0.3),
    ("usr-client-10", "Василь Гнатюк", "vasyl.hnatiuk@example.ua", LoyaltyTier.STANDARD, 0.0, 0.3),
]
# Ваги вибору для client_1 (Іван Петренко) і client_2 (Олена Коваленко)
BASE_GUEST_WEIGHTS = [1.1, 0.75]

# Разові гості: більшість відвідувачів готелю приїжджає один-два рази
WEEK_AROUND_TODAY = 7  # дні до і після сьогодні, де номери завантажені майже повністю
FREE_TONIGHT = ("102", "302")
# Скільки минулих проживань щонайбільше в демо-гостей: Іван – Gold, за крок до Platinum,
# Олена – Gold. Так на демо видно прогрес картки лояльності.
STAY_CAPS = {"usr-client-01": 9, "usr-client-02": 8}

ONE_TIME_GUESTS = 70
ONE_TIME_WEIGHT = 0.15
_FIRST_NAMES = ["Олег", "Марія", "Тарас", "Анна", "Богдан", "Софія", "Максим", "Вікторія", "Назар", "Дарина",
                "Остап", "Христина", "Ярослав", "Катерина", "Роман", "Ольга", "Віталій", "Леся", "Павло", "Іванна"]
_LAST_NAMES = ["Савчук", "Кравчук", "Литвиненко", "Остапчук", "Гаврилюк", "Пономаренко", "Дячук", "Юрченко",
               "Марчук", "Захарченко", "Ковальчук", "Руденко", "Поліщук", "Яковенко", "Мартинюк", "Семенко",
               "Білик", "Тимошенко", "Олійник", "Ткачук"]
_TRANSLIT = dict(zip("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя",
                     ["a", "b", "v", "h", "g", "d", "e", "ie", "zh", "z", "y", "i", "i", "i", "k", "l", "m", "n", "o",
                      "p", "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh", "shch", "", "iu", "ia"]))


def _translit(text: str) -> str:
    return "".join(_TRANSLIT.get(ch, ch) for ch in text.lower())


def _seed_one_time_guests(user_repo):
    """Детерміновано генерує разових гостів зі звичайними іменами (без повторів)."""
    rng = random.Random(7)
    pairs = [(f, l) for f in _FIRST_NAMES for l in _LAST_NAMES]
    rng.shuffle(pairs)
    guests = []
    for i, (first, last) in enumerate(pairs[:ONE_TIME_GUESTS], start=1):
        guests.append(user_repo.save(User(
            id=f"usr-guest-{i:03d}", full_name=f"{first} {last}",
            email=f"{_translit(first)}.{_translit(last)}@example.ua", role=UserRole.CLIENT,
            phone=f"+38067{rng.randint(1000000, 9999999)}",
        )))
    return guests


def _seed_extra_guests(user_repo):
    guests = []
    for uid, name, email, tier, bonus, _ in EXTRA_GUESTS:
        guests.append(user_repo.save(User(id=uid, full_name=name, email=email, role=UserRole.CLIENT,
                                          loyalty_tier=tier, bonus_points=bonus)))
    return guests


def _seed_history(manager, room_repo, user_repo, booking_repo, rooms, services, guests, reserved) -> int:
    """
    Генерує історію бронювань без перетинів дат у кожному номері: минулі проживання
    (виселено / іноді скасовано), поточні (заселено) та майбутні (створено / підтверджено).
    Номери завантажені щільно, а тиждень до і після сьогодні – майже повністю: так на демо
    видно поточних гостей, заїзди й виїзди сьогодні та найближчі бронювання. Далі ніж за
    тиждень наперед бронювань менше, щоб на ці дати лишалися вільні номери.
    Генерація детермінована (random.Random(42)), але дати рахуються від сьогодні.
    Вартість рахує BookingService — так само, як для справжніх бронювань.
    """
    from app.services.booking_service import create_booking_service

    pricing = create_booking_service(manager)
    rng = random.Random(42)
    today = date.today()
    weights = BASE_GUEST_WEIGHTS + [g[5] for g in EXTRA_GUESTS]
    weights += [ONE_TIME_WEIGHT] * (len(guests) - len(weights))
    busy = {}
    guest_busy = {}  # один гість не може жити у двох номерах одночасно
    for b in reserved:
        guest_busy.setdefault(b.guest.id, []).append((b.check_in_date, b.check_out_date))
    for b in reserved:
        busy.setdefault(b.room.id, []).append((b.check_in_date, b.check_out_date))

    near = timedelta(days=WEEK_AROUND_TODAY)
    stays = {}  # минулі проживання гостя (з урахуванням скасованих – із запасом)
    count = 0
    for room in rooms:
        day = today - timedelta(days=175 - rng.randint(0, 6))
        while True:
            check_in, nights = day, rng.randint(1, 6)
            check_out = check_in + timedelta(days=nights)
            if check_out > today + timedelta(days=25):
                break
            # Пауза між гостями: біля сьогодні – 0–1 день, в історії – до 3 днів
            in_week = today - near <= check_out and check_in <= today + near
            day = check_out + timedelta(days=rng.randint(0, 1) if in_week else rng.randint(0, 3))
            if check_out == today:
                day = today  # хто виїжджає сьогодні, на того місце одразу заїжджає новий гість
            if any(check_in < end and check_out > start for start, end in busy.get(room.id, [])):
                continue
            # Пара номерів сьогодні вільна – щоб на демо можна було забронювати й заселити гостя одразу
            if room.room_number in FREE_TONIGHT and check_in <= today <= check_out:
                continue
            # Далі ніж за тиждень наперед бронювань менше — щоб на ці дати лишались вільні номери
            if check_in > today + near and rng.random() < 0.65:
                continue

            guest = rng.choices(guests, weights=weights)[0]
            for _ in range(20):
                overlaps = any(check_in < end and check_out > start for start, end in guest_busy.get(guest.id, []))
                over_cap = check_out < today and stays.get(guest.id, 0) >= STAY_CAPS.get(guest.id, 10**6)
                if not overlaps and not over_cap:
                    break
                guest = rng.choices(guests, weights=weights)[0]
            guest_busy.setdefault(guest.id, []).append((check_in, check_out))
            if check_out < today:
                stays[guest.id] = stays.get(guest.id, 0) + 1
            chosen = [s for s in services if rng.random() < 0.3]
            quote = pricing.calculate_price(guest, room, check_in, check_out, chosen)

            if check_out < today:
                status = BookingStatus.CANCELLED if rng.random() < 0.08 else BookingStatus.CHECKED_OUT
            elif check_in < today:
                status = BookingStatus.CHECKED_IN  # проживає; якщо виїзд сьогодні – чекає на виселення
            elif check_in == today:
                status = BookingStatus.CONFIRMED  # заїзд сьогодні – чекає на заселення
            else:
                status = rng.choice([BookingStatus.CREATED, BookingStatus.CONFIRMED])

            count += 1
            # Бронювання створюють заздалегідь; для майбутніх заїздів дата створення не пізніша за «зараз»
            created_at = min(
                datetime.combine(check_in - timedelta(days=rng.randint(2, 20)), datetime.min.time()),
                datetime.now() - timedelta(hours=count % 72 + 1),
            )
            booking_repo.create(Booking(
                id=f"bk-hist-{count:03d}", guest=guest, room=room,
                check_in_date=check_in, check_out_date=check_out, services=chosen,
                status=status, total_price=quote.total, earned_bonus_points=quote.bonus_to_earn,
                created_at=created_at,
            ))
            if status == BookingStatus.CHECKED_IN:
                room_repo.update_status(room.id, RoomStatus.OCCUPIED)
    return count


def _sync_loyalty_tiers(user_repo, booking_repo) -> None:
    """
    Рівень картки рахується за тими самими порогами, що й у LoyaltyBonusListener
    (Silver — 2, Gold — 5, Platinum — 10 завершених проживань), інакше в звіті про
    постійних клієнтів гість з 25 візитами мав би картку Standard.
    """
    from app.domain.events import LoyaltyBonusListener

    tiers = LoyaltyBonusListener(user_repo, booking_repo)
    for user in user_repo.get_all():
        if user.role != UserRole.CLIENT:
            continue
        user.loyalty_tier = tiers._calc_tier(LoyaltyTier.STANDARD, user.id)
        user_repo.save(user)


def _seed_bonus_ledger(manager, user_repo, booking_repo) -> int:
    """
    Відтворює бонусний рахунок кожного клієнта в хронологічному порядку:
    кешбек у день виселення, повернення наступного дня після скасування, а постійні
    гості частину нових бронювань оплачують накопиченими бонусами (до 30 % суми).
    Сума такого бронювання та кешбек з нього зменшуються, як і в BookingService.
    Баланс клієнта дорівнює останньому залишку в журналі, тож картка й історія сходяться.
    """
    from app.domain.models.entities import BonusTransaction
    from app.domain.models.enums import BonusOperation as Op
    from app.repositories import LoyaltyTransactionRepository

    rng = random.Random(11)
    now = datetime.now()
    timeline = {}
    for b in booking_repo.get_all():
        events = timeline.setdefault(b.guest.id, [])
        events.append((b.created_at, "create", b))
        if b.status == BookingStatus.CANCELLED:
            events.append((b.created_at + timedelta(days=1), "cancel", b))
        elif b.status == BookingStatus.CHECKED_OUT:
            events.append((min(datetime.combine(b.check_out_date, time(12, 0)), now), "check_out", b))

    ledger, repriced = [], []
    for user in user_repo.get_all():
        if user.role != UserRole.CLIENT:
            continue
        balance = 0.0

        def record(op, points, booking, moment):
            nonlocal balance
            balance = round(balance + points, 2)
            ledger.append(BonusTransaction(user_id=user.id, booking_id=booking.id, operation=op,
                                           points=round(points, 2), balance_after=balance, created_at=moment))

        for moment, kind, b in sorted(timeline.get(user.id, []), key=lambda e: (e[0], e[1] != "create")):
            if kind == "create":
                if not b.used_bonus_points and balance >= 300 and rng.random() < 0.4:
                    used = min(balance, round(b.total_price * 0.3, -1))
                    ratio = (b.total_price - used) / b.total_price
                    b.used_bonus_points = used
                    b.total_price = round(b.total_price - used, 2)
                    b.earned_bonus_points = round(b.earned_bonus_points * ratio, 2)
                    repriced.append(b)
                if b.used_bonus_points:
                    record(Op.SPENT, -min(b.used_bonus_points, balance), b, moment)
            elif kind == "cancel" and b.used_bonus_points:
                record(Op.REFUNDED, b.used_bonus_points, b, moment)
            elif kind == "check_out" and b.earned_bonus_points > 0:
                record(Op.EARNED, b.earned_bonus_points, b, moment)
        user_repo.update_bonus_points(user.id, balance)

    with manager.connection() as conn:
        conn.executemany(
            "UPDATE bookings SET total_price = ?, used_bonus_points = ?, earned_bonus_points = ? WHERE id = ?;",
            [(b.total_price, b.used_bonus_points, b.earned_bonus_points, b.id) for b in repriced],
        )
    LoyaltyTransactionRepository(manager).add_many(ledger)
    return len(ledger)


def _seed_notifications(manager, booking_repo) -> int:
    """
    Відтворює події кожного демо-бронювання (створено → підтверджено → заселено → виселено
    або скасовано) і публікує їх через BookingEventManager. Сповіщення пише той самий
    NotificationListener, що й у роботі системи, тому тексти збігаються зі справжніми.
    Бонуси й статуси номерів тут не чіпаємо: вони вже задані в демо-даних.
    """
    from app.domain.events import BookingEvent, BookingEventManager, BookingEventType as E, NotificationListener
    from app.repositories import NotificationRepository

    notifier = NotificationListener()  # збираємо в outbox і зберігаємо однією транзакцією
    events = BookingEventManager()
    events.subscribe(notifier)

    now = datetime.now()
    for booking in booking_repo.get_all():
        created = booking.created_at
        check_in = datetime.combine(booking.check_in_date, time(14, 0))
        check_out = datetime.combine(booking.check_out_date, time(12, 0))
        confirmed = created + timedelta(hours=3)
        timeline = {
            BookingStatus.CREATED: [(E.CREATED, created)],
            BookingStatus.CONFIRMED: [(E.CREATED, created), (E.CONFIRMED, confirmed)],
            BookingStatus.CHECKED_IN: [(E.CREATED, created), (E.CONFIRMED, confirmed), (E.CHECKED_IN, check_in)],
            BookingStatus.CHECKED_OUT: [(E.CREATED, created), (E.CONFIRMED, confirmed), (E.CHECKED_IN, check_in),
                                        (E.CHECKED_OUT, check_out)],
            BookingStatus.CANCELLED: [(E.CREATED, created), (E.CANCELLED, created + timedelta(days=1))],
        }[booking.status]
        for event_type, moment in timeline:
            events.notify(BookingEvent(event_type, booking, occurred_at=min(moment, now)))

    NotificationRepository(manager).add_many(notifier.outbox)
    return len(notifier.outbox)


if __name__ == "__main__":
    seed_database()
