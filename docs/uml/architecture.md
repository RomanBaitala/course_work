# Архітектура системи

Схема модулів готелю «Брама» і залежностей між ними: стрілка веде від того, хто викликає, до того, кого викликають.
Біля модулів, де застосовано патерн GoF, вказано його назву.

```mermaid
flowchart LR
  ui[Веб-інтерфейс: сайт і адмінка] --> api[REST API / FastAPI routers]
  api --> auth[AuthService: сесії та ролі]
  api --> booking[BookingService — Facade]
  api --> reports[ReportService: звіти]
  api --> packages[Пакети проживання]
  api --> factory[RoomFactory — Factory Method]
  api --> repos[Repositories]

  booking --> director[BookingDirector: збирає пакет]
  director --> packages
  director --> builder[BookingBuilder — Builder]
  booking --> builder
  booking --> extras[Ціна послуг — Decorator]
  booking --> pricing[Тарифи — Strategy]
  booking --> lifecycle[Життєвий цикл — State]
  booking --> events[BookingEventManager — Observer]

  events --> notifications[NotificationListener: лист / SMS]
  events --> loyalty[LoyaltyBonusListener: бонуси й рівні]
  events --> roomstatus[RoomStatusListener: статус номера]

  auth --> repos
  booking --> repos
  reports --> repos
  notifications --> repos
  loyalty --> repos
  roomstatus --> repos
  repos --> factory
  repos --> db[(SQLite)]
```

- **Веб-інтерфейс** (`frontend/public`) звертається лише до REST API.
- **REST API** (`app/api/v1`) перевіряє сесію й роль (`app/api/deps.py`). Бронювання, звіти та вхід передає сервісам; прості операції без бізнес-правил (каталог, CRUD номерів і послуг в адмінці) виконує напряму через репозиторії. Новий номер в адмінці створюється через RoomFactory.
- **BookingService** (`app/services/booking_service.py`) — єдина точка входу для бронювань: збирає бронювання (Builder, для пакетів — через BookingDirector), рахує ціну (Decorator + Strategy), змінює статус (State) і публікує події.
- **BookingEventManager** розсилає події слухачам: сповіщення, бонуси, статус номера. Слухачів підписують під час створення сервісу (`create_booking_service`), тож новий слухач додається без змін у логіці бронювання. Кожен слухач зберігає свої зміни через репозиторії.
- **Repositories** (`app/repositories`) — єдине місце, де є SQL. RoomRepository відновлює номер потрібного класу (EconomyRoom, StandardRoom, DeluxeRoom) через RoomFactory.

Джерело схеми — [`architecture.mmd`](architecture.mmd); GitHub показує її прямо на цій сторінці.
