# Діаграма класів

Загальна діаграма показує доменні класи, класи патернів GoF, репозиторії доступу до даних і зв'язки між ними. Кольори патернів: Factory Method, Builder і Observer — за Додатком В методички; для Decorator, Strategy, State і Facade методичка кольорів не задає, тому вибрано власні. Доменні класи без кольору, репозиторії – білі з сірою рамкою.

Джерело — [`classes.mmd`](classes.mmd).

| Колір | Патерн |
|---|---|
| коричневий (Додаток В) `#e3c9a8` | Factory Method |
| помаранчевий (Додаток В) `#ffd8a8` | Builder |
| зелений (Додаток В) `#c3e6c3` | Observer |
| блакитний `#cfe3fb` | Decorator |
| фіолетовий `#e0d4f7` | Strategy |
| бірюзовий `#c3ece6` | State |
| сірий `#e2e4e6` | Facade |

## Загальна діаграма

```mermaid
classDiagram
  direction LR
  class User
  class Room
  class AdditionalService
  class Booking
  Booking --> User : guest
  Booking --> Room : room
  Booking o-- AdditionalService : services

  class RoomFactory { <<abstract>> }
  RoomFactory <|-- EconomyRoomFactory
  RoomFactory <|-- StandardRoomFactory
  RoomFactory <|-- DeluxeRoomFactory
  RoomFactoryProvider o-- RoomFactory
  Room <|-- EconomyRoom
  Room <|-- StandardRoom
  Room <|-- DeluxeRoom
  RoomFactory ..> Room : creates

  BookingDirector --> BookingBuilder
  BookingDirector ..> StayPackage
  BookingBuilder ..> Booking : creates

  class PricedItem { <<abstract>> }
  class ServiceDecorator { <<abstract>> }
  PricedItem <|-- BaseRoomStay
  PricedItem <|-- ServiceDecorator
  ServiceDecorator o-- PricedItem : wrappee
  ServiceDecorator <|-- PerNightServiceDecorator
  ServiceDecorator <|-- OneTimeServiceDecorator

  class PricingStrategy { <<abstract>> }
  PricingStrategy <|-- StandardPricingStrategy
  PricingStrategy <|-- LongStayDiscountStrategy
  PricingStrategy <|-- LoyaltyPricingStrategy
  PricingStrategy <|-- WeekendSurchargeStrategy
  PricingCalculatorContext o-- PricingStrategy

  class BookingState { <<abstract>> }
  BookingLifecycle o-- BookingState : state
  BookingLifecycle --> Booking
  BookingState <|-- CreatedState
  BookingState <|-- ConfirmedState
  BookingState <|-- CheckedInState
  BookingState <|-- CheckedOutState
  BookingState <|-- CancelledState

  class BookingEventListener { <<interface>> }
  BookingEventManager o-- BookingEventListener
  BookingEventManager ..> BookingEvent
  BookingEventListener <|.. NotificationListener
  BookingEventListener <|.. LoyaltyBonusListener
  BookingEventListener <|.. RoomStatusListener

  BookingService ..> BookingDirector
  BookingService ..> BookingBuilder
  BookingService ..> PricedItem
  BookingService ..> PricingCalculatorContext
  BookingService ..> BookingLifecycle
  BookingService --> BookingEventManager
  class UserRepository
  class RoomRepository
  class ServiceRepository
  class BookingRepository
  class PackageRepository
  class LoyaltyTransactionRepository
  class NotificationRepository
  class BonusTransaction
  BookingService --> UserRepository
  BookingService --> RoomRepository
  BookingService --> ServiceRepository
  BookingService --> BookingRepository
  BookingService --> PackageRepository
  BookingService --> LoyaltyTransactionRepository : ledger
  RoomRepository ..> RoomFactoryProvider : restores rooms
  PackageRepository ..> StayPackage : loads
  LoyaltyTransactionRepository ..> BonusTransaction : stores
  LoyaltyBonusListener --> LoyaltyTransactionRepository : ledger
  NotificationListener --> NotificationRepository
  style RoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style EconomyRoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style StandardRoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style DeluxeRoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style RoomFactoryProvider fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style EconomyRoom fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style StandardRoom fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style DeluxeRoom fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style BookingBuilder fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style BookingDirector fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style StayPackage fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style PricedItem fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style BaseRoomStay fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style ServiceDecorator fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style PerNightServiceDecorator fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style OneTimeServiceDecorator fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style PricingStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style StandardPricingStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style LongStayDiscountStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style LoyaltyPricingStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style WeekendSurchargeStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style PricingCalculatorContext fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style BookingLifecycle fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style BookingState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CreatedState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style ConfirmedState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CheckedInState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CheckedOutState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CancelledState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style BookingEventManager fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style BookingEventListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style BookingEvent fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style NotificationListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style LoyaltyBonusListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style RoomStatusListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style BookingService fill:#e2e4e6,stroke:#495057,stroke-width:1.5px,color:#1b1b1b
  style UserRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style RoomRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style ServiceRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style BookingRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style PackageRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style LoyaltyTransactionRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style NotificationRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
```

## Патерни детально

### Factory Method

Файл: `backend/app/domain/factories/room_factory.py`. Кожна категорія номера має власні правила за замовчуванням: ціну, місткість, зручності, опис. Адмінка створює номер через фабрику, а RoomRepository відновлює з БД об'єкт потрібного класу.

```mermaid
classDiagram
  direction TB
  class RoomFactory {
    <<abstract>>
    +create_room(room_number, ...) Room*
  }
  class EconomyRoomFactory {
    +create_room(room_number, ...) Room
  }
  class StandardRoomFactory {
    +create_room(room_number, ...) Room
  }
  class DeluxeRoomFactory {
    +create_room(room_number, ...) Room
  }
  class RoomFactoryProvider {
    -_factories: Dict~RoomType, RoomFactory~
    +get_factory(room_type)$ RoomFactory
    +create_room(room_type, ...)$ Room
  }
  class Room {
    +room_number: str
    +room_type: RoomType
    +base_price_per_night: float
    +capacity: int
    +amenities: Set~Amenity~
    +status: RoomStatus
    +is_available() bool
  }
  RoomFactory <|-- EconomyRoomFactory
  RoomFactory <|-- StandardRoomFactory
  RoomFactory <|-- DeluxeRoomFactory
  RoomFactoryProvider o-- RoomFactory
  Room <|-- EconomyRoom
  Room <|-- StandardRoom
  Room <|-- DeluxeRoom
  EconomyRoomFactory ..> EconomyRoom : creates
  StandardRoomFactory ..> StandardRoom : creates
  DeluxeRoomFactory ..> DeluxeRoom : creates
  style RoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style EconomyRoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style StandardRoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style DeluxeRoomFactory fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style RoomFactoryProvider fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style EconomyRoom fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style StandardRoom fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
  style DeluxeRoom fill:#e3c9a8,stroke:#7a4e24,stroke-width:1.5px,color:#1b1b1b
```

### Builder

Файл: `backend/app/domain/builders/booking_builder.py, packages.py`. Бронювання збирається покроково з багатьох частин (гість, номер, дати, послуги, бонуси, ціна) з перевіркою на кожному кроці. Director збирає готові пакети (romantic, business, vip) за їхніми правилами; склад і умови пакетів зберігаються в БД і читаються через PackageRepository.

```mermaid
classDiagram
  direction LR
  class BookingBuilder {
    -_guest: User
    -_room: Room
    -_services: List~AdditionalService~
    -_used_bonus_points: float
    +reset() BookingBuilder
    +set_guest(guest) BookingBuilder
    +set_room(room) BookingBuilder
    +set_dates(check_in, check_out) BookingBuilder
    +add_services(services) BookingBuilder
    +apply_bonus_points(points) BookingBuilder
    +set_pricing(total, earned) BookingBuilder
    +build() Booking
  }
  class BookingDirector {
    +construct_basic_stay(builder, ...)$ BookingBuilder
    +construct_package(builder, ...)$ BookingBuilder
  }
  class StayPackage {
    +code: str
    +title: str
    +description: str
    +service_ids: Tuple~str~
    +room_types: FrozenSet~RoomType~
    +min_nights: int
  }
  class PackageRepository {
    +get_by_code(code) StayPackage
    +get_all() List~StayPackage~
    +save(package) StayPackage
  }
  class Booking {
    +guest: User
    +room: Room
    +services: List~AdditionalService~
    +status: BookingStatus
    +total_price: float
  }
  BookingDirector --> BookingBuilder : керує
  BookingDirector ..> StayPackage : правила пакета
  BookingBuilder ..> Booking : build()
  PackageRepository ..> StayPackage : завантажує з БД
  style PackageRepository fill:#ffffff,stroke:#868e96,stroke-width:1.5px,color:#1b1b1b
  style BookingBuilder fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style BookingDirector fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style StayPackage fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
```

### Decorator

Файл: `backend/app/domain/pricing/service_decorator.py`. Кожна послуга «загортає» вартість проживання й додає свою ціну: харчування — за кожну ніч, решта — разово. Звідси ж будуються рядки чека.

```mermaid
classDiagram
  direction TB
  class PricedItem {
    <<abstract>>
    +nights: int
    +calculate_cost() float*
    +get_receipt_lines() List*
  }
  class BaseRoomStay {
    +room: Room
    -_nights: int
    +calculate_cost() float
  }
  class ServiceDecorator {
    <<abstract>>
    -_wrappee: PricedItem
    +service: AdditionalService
    +service_cost() float*
    +calculate_cost() float
  }
  class PerNightServiceDecorator {
    +service_cost() float
  }
  class OneTimeServiceDecorator {
    +service_cost() float
  }
  PricedItem <|-- BaseRoomStay
  PricedItem <|-- ServiceDecorator
  ServiceDecorator o-- PricedItem : wrappee
  ServiceDecorator <|-- PerNightServiceDecorator
  ServiceDecorator <|-- OneTimeServiceDecorator
  style PricedItem fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style BaseRoomStay fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style ServiceDecorator fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style PerNightServiceDecorator fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style OneTimeServiceDecorator fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
```

### Strategy

Файл: `backend/app/domain/pricing/pricing_strategy.py`. Тариф обирається на сервері під конкретне бронювання: доплата вихідного дня, знижка за тривале проживання або за рівнем картки. Новий тариф — новий клас без змін у сервісі.

```mermaid
classDiagram
  direction TB
  class PricingCalculatorContext {
    +strategy: PricingStrategy
    +calculate(base_amount, nights, guest) float
  }
  class PricingStrategy {
    <<abstract>>
    +calculate_price(base_amount, nights, guest) float*
    +get_description() str*
  }
  class StandardPricingStrategy {
    +calculate_price(...) float
  }
  class LongStayDiscountStrategy {
    +calculate_price(...) float
  }
  class LoyaltyPricingStrategy {
    +calculate_price(...) float
  }
  class WeekendSurchargeStrategy {
    -surcharge_rate: float
    +calculate_price(...) float
  }
  PricingCalculatorContext o-- PricingStrategy : strategy
  PricingStrategy <|-- StandardPricingStrategy
  PricingStrategy <|-- LongStayDiscountStrategy
  PricingStrategy <|-- LoyaltyPricingStrategy
  PricingStrategy <|-- WeekendSurchargeStrategy
  style PricingStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style StandardPricingStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style LongStayDiscountStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style LoyaltyPricingStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style WeekendSurchargeStrategy fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style PricingCalculatorContext fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
```

### State

Файл: `backend/app/domain/booking/booking_state.py`. Що можна робити з бронюванням, залежить від його статусу. Кожен стан сам вирішує, які дії дозволені; недопустимий перехід дає помилку 409, а адмінка показує лише дозволені кнопки.

```mermaid
classDiagram
  direction TB
  class BookingLifecycle {
    +booking: Booking
    -_state: BookingState
    +history: List~BookingStatus~
    +transition_to(state_cls)
    +apply_action(action)
    +allowed_actions() List~str~
  }
  class BookingState {
    <<abstract>>
    +status: BookingStatus
    +confirm()
    +check_in(today)
    +check_out()
    +cancel()
    +extend(new_check_out)
    +allowed_actions() List~str~
  }
  class CreatedState {
    +confirm()
    +cancel()
    +extend(new_check_out)
  }
  class ConfirmedState {
    +check_in(today)
    +cancel()
    +extend(new_check_out)
  }
  class CheckedInState {
    +check_out()
    +extend(new_check_out)
  }
  class CheckedOutState
  class CancelledState
  BookingLifecycle o-- BookingState : state
  BookingState <|-- CreatedState
  BookingState <|-- ConfirmedState
  BookingState <|-- CheckedInState
  BookingState <|-- CheckedOutState
  BookingState <|-- CancelledState
  style BookingLifecycle fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style BookingState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CreatedState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style ConfirmedState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CheckedInState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CheckedOutState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style CancelledState fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
```

### Observer

Файл: `backend/app/domain/events/`. Після зміни бронювання сервіс публікує подію, а слухачі незалежно реагують: надсилають сповіщення, нараховують кешбек і рівень картки, змінюють статус номера.

```mermaid
classDiagram
  direction TB
  class BookingEventManager {
    -_listeners: Dict~type, List~
    +subscribe(listener, event_type)
    +unsubscribe(listener, event_type)
    +notify(event)
  }
  class BookingEventListener {
    <<interface>>
    +update(event)*
  }
  class BookingEvent {
    +event_type: BookingEventType
    +booking: Booking
    +occurred_at: datetime
  }
  class NotificationListener {
    +store: NotificationStore
    +update(event)
  }
  class LoyaltyBonusListener {
    +user_repo
    +booking_repo
    +ledger: BonusLedger
    +update(event)
  }
  class RoomStatusListener {
    +room_repo
    +update(event)
  }
  BookingEventManager o-- "*" BookingEventListener
  BookingEventManager ..> BookingEvent : notify()
  BookingEventListener <|.. NotificationListener
  BookingEventListener <|.. LoyaltyBonusListener
  BookingEventListener <|.. RoomStatusListener
  style BookingEventManager fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style BookingEventListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style BookingEvent fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style NotificationListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style LoyaltyBonusListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style RoomStatusListener fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
```

### Facade

Файл: `backend/app/services/booking_service.py`. Одна точка входу для API: ховає за кількома методами роботу з репозиторіями, Builder, Decorator, Strategy, State і Observer.

```mermaid
classDiagram
  direction LR
  class BookingService {
    +users
    +rooms
    +services
    +bookings
    +events: BookingEventManager
    +ledger: LoyaltyTransactionRepository
    +packages: PackageRepository
    +quote(...) PriceQuote
    +create_booking(...) Booking
    +change_status(id, action) Booking
    +cancel_booking(id) Booking
    +extend_booking(id, new_check_out) Booking
  }
  BookingService ..> BookingDirector : Builder
  BookingService ..> BookingBuilder : Builder
  BookingService ..> PricedItem : Decorator
  BookingService ..> PricingCalculatorContext : Strategy
  BookingService ..> BookingLifecycle : State
  BookingService --> BookingEventManager : Observer
  style BookingBuilder fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style BookingDirector fill:#ffd8a8,stroke:#d9480f,stroke-width:1.5px,color:#1b1b1b
  style PricedItem fill:#cfe3fb,stroke:#1864ab,stroke-width:1.5px,color:#1b1b1b
  style PricingCalculatorContext fill:#e0d4f7,stroke:#5f3dc4,stroke-width:1.5px,color:#1b1b1b
  style BookingLifecycle fill:#c3ece6,stroke:#0c8599,stroke-width:1.5px,color:#1b1b1b
  style BookingEventManager fill:#c3e6c3,stroke:#2b8a3e,stroke-width:1.5px,color:#1b1b1b
  style BookingService fill:#e2e4e6,stroke:#495057,stroke-width:1.5px,color:#1b1b1b
```

## Таблиця патернів

| Патерн | Класи | Файл | Навіщо |
|---|---|---|---|
| Factory Method | RoomFactory, EconomyRoomFactory, StandardRoomFactory, DeluxeRoomFactory, RoomFactoryProvider | `domain/factories/room_factory.py` | Кожна категорія номера має власні правила за замовчуванням: ціну, місткість, зручності, опис. Адмінка створює номер через фабрику, а RoomRepository відновлює з БД об'єкт потрібного класу. |
| Builder | BookingBuilder, BookingDirector, StayPackage | `domain/builders/booking_builder.py, packages.py` | Бронювання збирається покроково з багатьох частин (гість, номер, дати, послуги, бонуси, ціна) з перевіркою на кожному кроці. Director збирає готові пакети (romantic, business, vip) за їхніми правилами; склад і умови пакетів зберігаються в БД і читаються через PackageRepository. |
| Decorator | PricedItem, BaseRoomStay, ServiceDecorator, PerNightServiceDecorator, OneTimeServiceDecorator | `domain/pricing/service_decorator.py` | Кожна послуга «загортає» вартість проживання й додає свою ціну: харчування — за кожну ніч, решта — разово. Звідси ж будуються рядки чека. |
| Strategy | PricingStrategy, Standard / LongStayDiscount / Loyalty / WeekendSurcharge, PricingCalculatorContext | `domain/pricing/pricing_strategy.py` | Тариф обирається на сервері під конкретне бронювання: доплата вихідного дня, знижка за тривале проживання або за рівнем картки. Новий тариф — новий клас без змін у сервісі. |
| State | BookingLifecycle, BookingState, CreatedState, ConfirmedState, CheckedInState, CheckedOutState, CancelledState | `domain/booking/booking_state.py` | Що можна робити з бронюванням, залежить від його статусу. Кожен стан сам вирішує, які дії дозволені; недопустимий перехід дає помилку 409, а адмінка показує лише дозволені кнопки. |
| Observer | BookingEventManager, BookingEventListener, NotificationListener, LoyaltyBonusListener, RoomStatusListener | `domain/events/` | Після зміни бронювання сервіс публікує подію, а слухачі незалежно реагують: надсилають сповіщення, нараховують кешбек і рівень картки, змінюють статус номера. |
| Facade | BookingService | `services/booking_service.py` | Одна точка входу для API: ховає за кількома методами роботу з репозиторіями, Builder, Decorator, Strategy, State і Observer. |

Singleton і Template Method, які згадувались у початковому плані, не використовуються: для них у проєкті не знайшлося реальної потреби, а патерни додавались лише там, де вони розв'язують конкретну задачу.
