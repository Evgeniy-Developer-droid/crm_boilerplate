# CRM Boilerplate — Backend

Абстрактний FastAPI-бекенд, призначений для форкання під конкретні CRM-вертикалі.
Кожен форк — **окремий деплой** із власною БД і незалежним кодом.

---

## Зміст

1. [Стек](#1-стек)
2. [Структура проєкту](#2-структура-проєкту)
3. [Доменна модель ядра](#3-доменна-модель-ядра)
4. [API — повний перелік ендпоінтів](#4-api--повний-перелік-ендпоінтів)
5. [Локальний запуск](#5-локальний-запуск)
6. [Змінні оточення](#6-змінні-оточення)
7. [Робота з БД і міграціями](#7-робота-з-бд-і-міграціями)
8. [Форкання та розширення під вертикаль](#8-форкання-та-розширення-під-вертикаль)
   - [Покроковий чекліст форку](#81-покроковий-чекліст-форку)
   - [Додавання detail-моделі](#82-додавання-detail-моделі)
   - [Кастомна бізнес-логіка в Service](#83-кастомна-бізнес-логіка-в-service)
   - [Новий ендпоінт поверх ядра](#84-новий-ендпоінт-поверх-ядра)
   - [Розширення Public Booking](#85-розширення-public-booking)
   - [Підключення реального SMS/Telegram-провайдера](#86-підключення-реального-smstelegram-провайдера)
   - [Приклади для 4 цільових CRM](#87-приклади-для-4-цільових-crm)
9. [Celery-задачі](#9-celery-задачі)
10. [WebSocket](#10-websocket)
11. [Деплой на prod (SSH)](#11-деплой-на-prod-ssh)
12. [Патерни коду](#12-патерни-коду)

---

## 1. Стек

| Компонент | Вибір |
|---|---|
| Мова / фреймворк | Python 3.12 + FastAPI |
| ORM / міграції | SQLAlchemy 2.0 (async) + Alembic |
| БД | PostgreSQL 16 |
| Кеш / брокер | Redis 7 |
| Фонові задачі | Celery 5 + Celery beat |
| Реалтайм | FastAPI WebSockets + Redis pub/sub |
| Автентифікація | JWT (access + refresh), RBAC |
| Контейнеризація | Docker + docker-compose |
| Тести | pytest + pytest-asyncio + httpx |
| Лінт / типи | ruff + mypy |

---

## 2. Структура проєкту

```
backend/
├── app/
│   ├── core/                     # Наскрізні речі: не містять бізнес-логіки
│   │   ├── base.py               # DeclarativeBase + UUIDMixin / TimestampMixin / CustomAttributesMixin
│   │   ├── config.py             # Pydantic Settings, читає .env
│   │   ├── db.py                 # AsyncEngine + get_db() залежність
│   │   ├── redis.py              # Shared async Redis клієнт (get_redis())
│   │   ├── repository.py         # BaseRepository[ModelType] — generic async CRUD
│   │   ├── service.py            # CRUDService[ModelType] — generic thin service layer
│   │   ├── security.py           # JWT encode/decode, hash_password, get_current_user, require_role()
│   │   ├── schemas.py            # ORMBaseSchema, TimestampedReadSchema
│   │   └── exceptions.py         # NotFoundError, ConflictError + exception handlers
│   │
│   ├── modules/                  # Доменні модулі ядра — спільні для всіх вертикалей
│   │   ├── organizations/        # Organization, Branch (з slug для public booking)
│   │   ├── users/                # User, UserRole, JWT auth endpoints
│   │   ├── clients/              # Client, Tag (M2M)
│   │   ├── catalog/              # Offering (абстрактна послуга/курс/лістинг)
│   │   ├── scheduling/           # Resource, ScheduledEvent (публікує ws-події)
│   │   ├── deals/                # Deal, DealStatus (CRM pipeline)
│   │   ├── billing/              # Invoice, Payment (без платіжного шлюзу)
│   │   ├── notifications/        # NotificationTemplate, CommunicationLog, channel providers
│   │   └── public_booking/       # Неавторизований booking API + availability + rate limit
│   │
│   ├── websockets/               # ConnectionManager, Redis pub/sub bridge, ws router
│   ├── workers/                  # celery_app.py, tasks.py (нагадування), db.py (per-task engine)
│   ├── scripts/                  # seed_owner.py — bootstrap першого власника
│   ├── verticals/
│   │   └── example/              # Приклад vertical-розширення (видалити при форку)
│   └── main.py                   # FastAPI app, lifespan, всі роутери
│
├── migrations/                   # Alembic (async env.py), неймінг: {дата}_{лейбл}_{хеш}.py
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml        # prod: api, worker, beat, postgres, redis
│   └── docker-compose.dev.yml    # dev: + hot-reload, відкриті порти БД/Redis
├── tests/
│   └── conftest.py               # AsyncClient fixture
├── pyproject.toml
└── .env.example
```

---

## 3. Доменна модель ядра

Усі сутності мають `id (UUID)`, `created_at`, `updated_at`. Поле `custom_attributes: JSONB` присутнє там, де вказано у schema (Client, Offering, ScheduledEvent) — для легкого розширення без нової міграції.

```
Organization ─── Branch (slug, working_hours, timezone)
                   │
          ┌────────┼────────────┐
        User    Client       Offering (title, price, duration_minutes)
       (role)  (phone,email)  │              │
                │             │         Resource
              Tag (M2M)       └──── ScheduledEvent (start_at, end_at, status)
                                         │
                              Deal ──────┤
                                         │
                              Invoice ───┘
                                 └── Payment

  NotificationTemplate ─── CommunicationLog
  (channel/event_type/lang)  (audit trail)
```

**Ролі користувачів:** `owner` → `admin` → `manager` → `staff` (перевіряються через `require_role(...)` FastAPI-залежність).

---

## 4. API — повний перелік ендпоінтів

Усі ендпоінти під `/api/v1/`. Публічний booking — без автентифікації, захищений rate-limit'ом.
WebSocket — `/ws/branches/{branch_id}?token=<jwt_access_token>`.

| Модуль | Методи | Шлях | Мін. роль |
|---|---|---|---|
| Auth | POST | `/auth/login` | — |
| Auth | POST | `/auth/refresh` | — |
| Auth | GET | `/auth/me` | будь-яка |
| Users | GET / POST | `/users` | Owner, Admin |
| Users | GET / PATCH / DELETE | `/users/{id}` | Owner, Admin |
| Organizations | GET / POST | `/organizations` | — / Owner |
| Organizations | GET / PATCH / DELETE | `/organizations/{id}` | — / Owner |
| Branches | GET / POST | `/branches` | — / Owner, Admin |
| Branches | GET / PATCH / DELETE | `/branches/{id}` | — / Owner, Admin |
| Clients | GET / POST / PATCH | `/clients` | будь-яка |
| Clients | DELETE | `/clients/{id}` | Owner, Admin |
| Tags | GET / POST / PATCH / DELETE | `/tags` | Owner–Manager |
| Offerings | GET / POST / PATCH / DELETE | `/offerings` | будь-яка / Owner–Manager |
| Resources | GET / POST / PATCH / DELETE | `/resources` | будь-яка / Owner–Manager |
| Scheduled Events | GET / POST / PATCH / DELETE | `/scheduled-events` | будь-яка |
| Deals | GET / POST / PATCH / DELETE | `/deals` | будь-яка |
| Invoices | GET / POST / PATCH | `/invoices` | будь-яка |
| Invoices | DELETE | `/invoices/{id}` | Owner, Admin |
| Payments | GET / POST / PATCH | `/payments` | будь-яка |
| Payments | DELETE | `/payments/{id}` | Owner, Admin |
| Notification Templates | GET / POST / PATCH / DELETE | `/notification-templates` | Owner, Admin |
| Communication Logs | GET | `/communication-logs` | будь-яка |
| Public Booking | GET | `/public/{branch_slug}/offerings` | — (rate-limited) |
| Public Booking | GET | `/public/{branch_slug}/availability` | — (rate-limited) |
| Public Booking | POST | `/public/{branch_slug}/bookings` | — (rate-limited) |
| Vertical Example | GET / POST / PATCH / DELETE | `/vertical-example/barbershop-service-details` | будь-яка / Owner–Manager |
| WebSocket | WS | `/ws/branches/{branch_id}?token=...` | будь-яка (JWT) |
| Health | GET | `/health` | — |

---

## 5. Локальний запуск

```bash
# 1. Скопіювати змінні оточення
cp .env.example .env.dev   # відредагувати якщо потрібно

# 2. Підняти всі сервіси з hot-reload
cd docker
docker compose -f docker-compose.dev.yml up

# 3. Застосувати міграції
docker compose -f docker-compose.dev.yml exec api alembic upgrade head

# 4. Створити першого власника (bootstrap)
docker compose -f docker-compose.dev.yml exec api \
  python -m app.scripts.seed_owner \
  "My Barbershop" barbershop UA admin@example.com "MyPassword1!" "Власник"
```

Після цього API доступне на `http://localhost:8000`, Swagger — `http://localhost:8000/docs`.

### Локальний запуск без Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Потрібні PostgreSQL і Redis (будь-де, напр. docker run окремо)
export DATABASE_URL="postgresql+asyncpg://crm:crm@localhost:5432/crm"
export JWT_SECRET_KEY="change-me"
export REDIS_URL="redis://localhost:6379/0"

alembic upgrade head
python -m app.scripts.seed_owner "My CRM" barbershop UA admin@example.com pass123 "Admin"
uvicorn app.main:app --reload
```

---

## 6. Змінні оточення

| Змінна | Обов'язкова | Опис |
|---|---|---|
| `DATABASE_URL` | так | `postgresql+asyncpg://user:pass@host:port/db` |
| `REDIS_URL` | ні | `redis://redis:6379/0` (дефолт) |
| `CELERY_BROKER_URL` | ні | `redis://redis:6379/1` |
| `CELERY_RESULT_BACKEND` | ні | `redis://redis:6379/2` |
| `JWT_SECRET_KEY` | так | Довільний рядок ≥ 32 символи |
| `JWT_ALGORITHM` | ні | `HS256` (дефолт) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | ні | `30` (дефолт) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | ні | `30` (дефолт) |
| `CORS_ORIGINS` | ні | JSON-масив URL, напр. `["http://localhost:5173"]` |
| `POSTGRES_USER/PASSWORD/DB` | ні | Для docker-compose init |

---

## 7. Робота з БД і міграціями

Alembic налаштований на **async-режим** (`AsyncEngine` у `migrations/env.py`). Усі файли міграцій іменуються за форматом `{дата}_{лейбл}_{хеш}.py`.

```bash
# Генерація нової міграції після змін у моделях
alembic revision --autogenerate -m "add_property_details"

# Накочення всіх міграцій
alembic upgrade head

# Відкат на одну міграцію назад
alembic downgrade -1

# Переглянути поточний стан
alembic current
```

**Обов'язково** після будь-якої зміни моделі — нова міграція. Ніколи не редагуйте вже накочену міграцію.

Alembic підтягує всі моделі через явні імпорти у `migrations/env.py` — при додаванні нового модуля або vertical-моделі **треба додати рядок туди**:

```python
# migrations/env.py
from app.verticals.barbershop import models as _barbershop_models  # noqa: F401
```

---

## 8. Форкання та розширення під вертикаль

### 8.1 Покроковий чекліст форку

```
□  Форкнути / скопіювати репозиторій
□  Встановити vertical_type в Organization.settings або у seed_owner (barbershop / cleaning / tutoring / real_estate)
□  Видалити app/verticals/example/   (це лише приклад-шаблон)
□  Створити app/verticals/<назва>/    за тим самим шаблоном
□  Додати detail-моделі під вашу вертикаль (розділ 8.2)
□  Додати кастомну бізнес-логіку у Service-перевизначення (розділ 8.3)
□  Зареєструвати нові роутери у app/main.py
□  Додати імпорт нових моделей у migrations/env.py
□  Запустити alembic revision --autogenerate
□  Підключити реальний SMS/Telegram-провайдер (розділ 8.6)
□  Налаштувати Notification Templates через API (channel/event_type/language)
```

---

### 8.2 Додавання detail-моделі

Патерн: **1:1 таблиця з FK до core-сутності** (`Offering`, `ScheduledEvent`, `Client` і т.д.) замість додавання колонок до спільних таблиць.

**Файл: `app/verticals/barbershop/models.py`**
```python
import uuid
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin, UUIDMixin
from app.modules.catalog.models import Offering
from app.modules.clients.models import Client


class BarbershopServiceDetails(UUIDMixin, TimestampMixin, Base):
    """Вертикально-специфічні дані послуги: тривалість підготовки, потрібна консультація."""
    __tablename__ = "barbershop_service_details"

    offering_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("offerings.id", ondelete="CASCADE"),
        nullable=False, unique=True
    )
    requires_consultation: Mapped[bool] = mapped_column(default=False)
    skill_tags: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")

    offering: Mapped["Offering"] = relationship()


class ClientLoyalty(UUIDMixin, TimestampMixin, Base):
    """Програма лояльності для клієнта барбершопу."""
    __tablename__ = "barbershop_client_loyalty"

    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False, unique=True
    )
    points_balance: Mapped[int] = mapped_column(default=0)
    total_visits: Mapped[int] = mapped_column(default=0)
    allergies: Mapped[str | None] = mapped_column()  # нотатки про алергії

    client: Mapped["Client"] = relationship()
```

**Файл: `migrations/env.py`** — додати:
```python
from app.verticals.barbershop import models as _barbershop_models  # noqa: F401
```

Після цього — `alembic revision --autogenerate -m "add_barbershop_tables"`.

---

### 8.3 Кастомна бізнес-логіка в Service

Більшість сервісів успадковує від `CRUDService` і перевизначає тільки те, що відрізняється.

**Приклад: нарахування балів лояльності при завершенні запису**

```python
# app/verticals/barbershop/service.py
import uuid
from typing import Any

from sqlalchemy import select

from app.core.exceptions import NotFoundError
from app.core.service import CRUDService
from app.modules.scheduling.models import ScheduledEvent, ScheduledEventStatus
from app.modules.scheduling.service import ScheduledEventService
from app.verticals.barbershop.models import ClientLoyalty


class BarbershopEventService(ScheduledEventService):
    """Розширює core ScheduledEventService: нараховує бали лояльності при статусі 'completed'."""

    async def update(self, id: uuid.UUID, data: dict[str, Any]) -> ScheduledEvent:
        event = await super().update(id, data)
        if data.get("status") == ScheduledEventStatus.COMPLETED.value:
            await self._award_loyalty_points(event.client_id)
        return event

    async def _award_loyalty_points(self, client_id: uuid.UUID) -> None:
        result = await self.session.execute(
            select(ClientLoyalty).where(ClientLoyalty.client_id == client_id)
        )
        loyalty = result.scalar_one_or_none()
        if loyalty is None:
            loyalty = ClientLoyalty(client_id=client_id)
            self.session.add(loyalty)
        loyalty.points_balance += 10
        loyalty.total_visits += 1
        await self.session.flush()
```

**Реєстрація нового роутера замість core:**
```python
# app/verticals/barbershop/router.py  (замінює /scheduled-events у цьому форку)
events_router = APIRouter(prefix="/scheduled-events", tags=["scheduling"])

@events_router.patch("/{event_id}", response_model=ScheduledEventRead)
async def update_event(event_id: uuid.UUID, data: ScheduledEventUpdate, ...):
    return await BarbershopEventService(db).update(event_id, data.model_dump(exclude_unset=True))
```

```python
# app/main.py  — замінити core events_router на vertical
from app.verticals.barbershop.router import events_router  # замість modules.scheduling
app.include_router(events_router, prefix=API_PREFIX)
```

---

### 8.4 Новий ендпоінт поверх ядра

Вертикальний ендпоінт, якого в ядрі немає — наприклад, отримати зведений звіт по майстру за тиждень.

```python
# app/verticals/barbershop/reports_router.py
from datetime import date
import uuid
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import require_role
from app.modules.scheduling.models import ScheduledEvent, ScheduledEventStatus
from app.modules.users.models import UserRole

router = APIRouter(prefix="/reports/barbershop", tags=["barbershop-reports"])


@router.get("/master-summary/{resource_id}")
async def master_summary(
    resource_id: uuid.UUID,
    date_from: date,
    date_to: date,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER)),
) -> dict:
    result = await db.execute(
        select(
            func.count(ScheduledEvent.id).label("total"),
            func.count(ScheduledEvent.id).filter(
                ScheduledEvent.status == ScheduledEventStatus.COMPLETED
            ).label("completed"),
        ).where(
            ScheduledEvent.resource_id == resource_id,
            ScheduledEvent.start_at >= date_from,
            ScheduledEvent.start_at <= date_to,
        )
    )
    row = result.one()
    return {"total": row.total, "completed": row.completed}
```

---

### 8.5 Розширення Public Booking

**Налаштування розкладу** — заповніть `Branch.working_hours` при створенні філії:

```json
{
  "mon": [["09:00", "18:00"]],
  "tue": [["09:00", "18:00"]],
  "wed": [["09:00", "13:00"], ["14:00", "18:00"]],
  "thu": [["09:00", "18:00"]],
  "fri": [["09:00", "17:00"]],
  "sat": [["10:00", "15:00"]],
  "sun": []
}
```

Слоти генеруються автоматично рівними відрізками по `Offering.duration_minutes` у часовому поясі `Branch.timezone` (будь-який IANA timezone, наприклад `Europe/Kyiv`). Вже зайняті слоти (status `pending` або `confirmed`) виключаються.

**Додавання вибору майстра в public booking** — поточна реалізація перевіряє конфлікти на рівні всієї філії. Для вертикалі, де клієнт сам обирає майстра, перевизначте `availability.py`:

```python
# app/verticals/barbershop/availability.py
async def compute_available_slots(session, branch, offering, target_date, resource_id=None):
    """Перевизначена версія: враховує конкретного ресурсу/майстра, якщо resource_id вказано."""
    ...
    result = await session.execute(
        select(ScheduledEvent).where(
            ScheduledEvent.branch_id == branch.id,
            ScheduledEvent.resource_id == resource_id if resource_id else True,
            ScheduledEvent.status.in_([...]),
            ...
        )
    )
```

---

### 8.6 Підключення реального SMS/Telegram-провайдера

Усі канали реєструються у `app/modules/notifications/channels.py` через словник `CHANNEL_REGISTRY`. Замініть потрібний `LoggingChannel` на реальний адаптер.

**Приклад: TurboSMS (популярний Ukrainian SMS-провайдер)**

```python
# app/verticals/barbershop/sms_turbosms.py
import httpx
from app.modules.notifications.channels import NotificationChannel


class TurboSmsChannel(NotificationChannel):
    def __init__(self, api_key: str, sender: str) -> None:
        self.api_key = api_key
        self.sender = sender

    async def send(self, recipient: str, body: str) -> bool:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.turbosms.ua/message/send.json",
                json={
                    "recipients": [recipient],
                    "sms": {"sender": self.sender, "text": body},
                },
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
        return resp.status_code == 200
```

```python
# app/verticals/barbershop/setup.py  — викликати при старті (напр. у main.py lifespan)
from app.core.config import get_settings
from app.modules.notifications.channels import CHANNEL_REGISTRY, NotificationChannelType
from app.verticals.barbershop.sms_turbosms import TurboSmsChannel


def register_channels() -> None:
    settings = get_settings()
    CHANNEL_REGISTRY[NotificationChannelType.SMS] = TurboSmsChannel(
        api_key=settings.turbosms_api_key,   # додати в Settings + .env
        sender="Barbershop",
    )
```

```python
# app/main.py  — у lifespan після yield або перед app = FastAPI(...)
from app.verticals.barbershop.setup import register_channels
register_channels()
```

**Налаштування шаблонів через API** (після деплою):

```bash
curl -X POST http://localhost:8000/api/v1/notification-templates \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "organization_id": "<org_id>",
    "channel": "sms",
    "event_type": "reminder_24h",
    "language": "uk",
    "body_template": "Привіт {client_name}! Завтра о {start_at} чекаємо вас у {branch_name}."
  }'
```

Доступні плейсхолдери в `body_template`: `{client_name}`, `{branch_name}`, `{start_at}`.

---

### 8.7 Приклади для 4 цільових CRM

#### Барбершоп / б'юті

| Абстрактна сутність | Конкретний зміст |
|---|---|
| `Offering` | Стрижка, фарбування, манікюр (duration_minutes обов'язковий) |
| `Resource` | Майстер (linked_user_id = User) або крісло |
| `ScheduledEvent` | Запис до майстра |
| `Deal` | Не потрібен |
| `Client.preferred_language` | uk або en (для SMS-нагадувань) |

**Vertical-специфіка:**
- `BarbershopServiceDetails` — `skill_tags`, `requires_consultation`
- `ClientLoyalty` — бали, кількість відвідин, алергії
- Public booking увімкнений, слоти по майстрах
- Celery beat: нагадування за 24h та 1h по SMS/Viber

```
Офлайн-флоу: staff → POST /scheduled-events  (статус confirmed)
Онлайн-флоу: клієнт → POST /public/{slug}/bookings (статус pending → staff підтверджує)
```

---

#### Клінінгова компанія

| Абстрактна сутність | Конкретний зміст |
|---|---|
| `Offering` | Тип прибирання (стандарт, генеральне, після ремонту) |
| `ScheduledEvent` | Виїзд на об'єкт. `recurrence_rule` = "FREQ=WEEKLY;BYDAY=TU,FR" для регулярного прибирання |
| `Resource` | Бригада клінерів (resource_type=TEAM) |
| `Deal` | B2B-контракт на регулярне обслуговування офісу |
| `custom_attributes` на Event | `{"address": "вул. Шевченка 10, кв. 5", "area_sqm": 80}` |

**Vertical-специфіка:**
- `CleaningJobDetails` (1:1 до `ScheduledEvent`) — `checklist: JSONB`, `before_photo_url`, `after_photo_url`
- Ціна залежить від площі — перевизначити `PublicBookingService.create_booking` для розрахунку `Invoice` одразу після запису
- Celery-задача: авто-генерація наступного `ScheduledEvent` з `recurrence_rule` після завершення поточного

```python
# Приклад celery-задачі для повторюваних подій
@celery_app.task
def generate_next_recurring_event_task(event_id: str) -> None:
    run_async(lambda: _generate_next(uuid.UUID(event_id)))

async def _generate_next(event_id: uuid.UUID) -> None:
    async with task_session() as session:
        event = await session.get(ScheduledEvent, event_id)
        if event and event.recurrence_rule and event.status == ScheduledEventStatus.COMPLETED:
            # парсинг recurrence_rule (RRULE), розрахунок next_start_at
            next_start_at = parse_rrule_next(event.recurrence_rule, event.start_at)
            next_event = ScheduledEvent(
                branch_id=event.branch_id, client_id=event.client_id,
                offering_id=event.offering_id, resource_id=event.resource_id,
                start_at=next_start_at, end_at=next_start_at + (event.end_at - event.start_at),
                status=ScheduledEventStatus.CONFIRMED,
                recurrence_rule=event.recurrence_rule,
                custom_attributes=event.custom_attributes,
            )
            session.add(next_event)
            await session.commit()
```

---

#### Репетитори / мовні курси

| Абстрактна сутність | Конкретний зміст |
|---|---|
| `Offering` | Курс (англійська B2, іспанська A1) або тип уроку (індивідуальний/груповий) |
| `ScheduledEvent` | Урок, типово повторюваний (`recurrence_rule`). Груповий урок = кілька клієнтів per той самий event — додати M2M `event_students` |
| `Deal` | Пробний урок → продаж пакета. `pipeline_stage`: "trial" → "offer_sent" → "package_purchased" |
| `Invoice` | Оплата пакету занять, `line_items`: `[{"desc": "10 уроків англійської", "qty": 10, "price": 500}]` |

**Vertical-специфіка:**
- `CourseLessonDetails` (1:1 до `ScheduledEvent`) — `homework_notes`, `attendance_status`, `level`
- `LessonPackage` — залишок кредитів уроків у клієнта (debited per `ScheduledEvent.status == COMPLETED`)
- Перевизначити `ScheduledEventService.update`: при COMPLETED — списати 1 урок з `LessonPackage`
- Public booking: клієнт записується на пробний урок → автоматично створюється `Deal` зі stage "trial"

---

#### Агентство нерухомості

| Абстрактна сутність | Конкретний зміст |
|---|---|
| `Offering` | Лістинг (квартира, будинок, комерція). `duration_minutes = null`, `custom_attributes`: `{"bedrooms": 3, "area_sqm": 85}` |
| `ScheduledEvent` | Перегляд об'єкта (`resource_id` = агент, `client_id` = покупець/орендар) |
| `Deal` | Ключова сутність: лід → перегляди → пропозиція → угода. `value` = комісія агентства |
| `Client` | Як покупець (`source = "buyer"`) або продавець (`source = "seller"`). Розрізнення через `custom_attributes` або `source` |

**Vertical-специфіка:**
- `PropertyListingDetails` (1:1 до `Offering`) — `address`, `area_sqm`, `bedrooms`, `listing_type (sale/rent)`, `price_uah`
- `DealDocument` (FK до `Deal`) — скан договору, акт приймання-передачі (зберігати URL у S3/Minio)
- Статус лістингу через `Offering.custom_attributes["listing_status"]`: `active → reserved → sold/rented`
- `ScheduledEvent` (перегляд) автоматично прив'язується до Deal при створенні — перевизначити service

---

## 9. Celery-задачі

Воркер запускається автоматично через `docker-compose`. Задачі визначені у `app/workers/tasks.py`.

**Важлива архітектурна деталь:** Celery-таски — синхронні функції, а вся БД-логіка — async (asyncpg). Щоб не ловити `"Future attached to a different loop"`, кожна задача піднімає власний `AsyncEngine` через `task_session()` у `workers/db.py` і виконує async-код через `asyncio.run()`. Не використовуйте `app.core.db.engine` всередині Celery-таск.

```python
# Патерн правильного async celery-task:
from app.workers.celery_app import celery_app
from app.workers.db import run_async, task_session


@celery_app.task(name="my_vertical.my_task")
def my_task_sync(some_id: str) -> None:
    run_async(lambda: _my_task_async(some_id))


async def _my_task_async(some_id: str) -> None:
    async with task_session() as session:
        # ваша async логіка
        ...
        await session.commit()
```

**Реєстрація задачі в beat-розкладі** (`app/workers/celery_app.py`):
```python
celery_app.conf.beat_schedule["my-periodic-task"] = {
    "task": "my_vertical.my_task",
    "schedule": 3600.0,  # кожну годину
}
```

Не забути також зробити `import` нового файлу з задачами у кінці `celery_app.py`:
```python
from app.workers import tasks, my_vertical_tasks  # noqa: F401
```

---

## 10. WebSocket

Клієнт (фронтенд) підключається за токеном:
```javascript
const ws = new WebSocket(
  `ws://localhost:8000/ws/branches/${branchId}?token=${accessToken}`
);
ws.onmessage = (e) => {
  const { event_type, payload } = JSON.parse(e.data);
  // event_type: "scheduled_event.created" | "scheduled_event.updated"
  // payload: { id, branch_id, client_id, offering_id, start_at, end_at, status }
  if (event_type === "scheduled_event.created") updateCalendar(payload);
};
```

Токен необхідно оновлювати при reconnect (`POST /api/v1/auth/refresh`).

**Додавання власної ws-події.** Щоб надіслати власну подію від вертикального сервісу:
```python
from app.websockets.events import publish_branch_event

await publish_branch_event(branch_id, "deal.status_changed", {"deal_id": str(deal.id), "stage": deal.pipeline_stage})
```

Це публікує повідомлення у Redis, яке автоматично доходить до всіх підключених клієнтів цієї філії незалежно від кількості API-інстансів.

---

## 11. Деплой на prod (SSH)

Стратегія: один `master`-бранч, один `prod`-сервер, автентифікація по SSH логін+пароль.

```bash
# На сервері — перший деплой
git clone <repo_url> /srv/crm
cd /srv/crm/backend
cp .env.example .env   # заповнити реальні значення
cd docker
docker compose up -d --build

# Накотити міграції
docker compose exec api alembic upgrade head

# Bootstrap власника
docker compose exec api python -m app.scripts.seed_owner \
  "Назва бізнесу" barbershop UA owner@crm.com "StrongPass!" "Власник"
```

```bash
# На сервері — оновлення (типовий деплой)
cd /srv/crm/backend
git pull origin master
cd docker
docker compose up -d --build
docker compose exec api alembic upgrade head
```

**Автоматизація (bash-скрипт на локальній машині):**
```bash
#!/bin/bash
# deploy.sh
SERVER="user@your-server-ip"
REMOTE_PATH="/srv/crm/backend"

ssh $SERVER "cd $REMOTE_PATH && git pull origin master && cd docker && docker compose up -d --build && docker compose exec -T api alembic upgrade head"
echo "Deployed!"
```

---

## 12. Патерни коду

### BaseRepository + CRUDService

Весь повторюваний CRUD-код живе в `app/core/repository.py` і `app/core/service.py`. Новий модуль потребує мінімум 3 рядки для повноцінного репозиторію та сервісу:

```python
# repository.py
class MyModelRepository(BaseRepository[MyModel]):
    model = MyModel

# service.py
class MyModelService(CRUDService[MyModel]):
    repository_cls = MyModelRepository
    not_found_message = "MyModel not found"
```

### Перевизначення create/update при складній логіці

```python
class MyService(CRUDService[MyModel]):
    repository_cls = MyModelRepository

    async def create(self, **data: Any) -> MyModel:
        # preprocessing
        data["computed_field"] = compute(data["input"])
        obj = await super().create(**data)          # або self.repo.create(**data)
        # postprocessing (email, log, event тощо)
        return obj

    async def update(self, id: uuid.UUID, data: dict[str, Any]) -> MyModel:
        obj = await super().update(id, data)
        # side-effects після оновлення
        return obj
```

### M2M-зв'язки у async-контексті

Присвоювати M2M-колекцію напряму **тільки після** `await session.refresh(obj, attribute_names=["relation_name"])`, інакше SQLAlchemy спробує lazy-load у async-сесії і впаде з `MissingGreenlet`. Приклад з `ClientService.create` у `app/modules/clients/service.py`.

### custom_attributes для легкого розширення

Поле `custom_attributes: JSONB` є у `Client`, `Offering`, `ScheduledEvent`. Використовуйте його для полів, де немає складних FK-зв'язків або пошуку:

```python
# Зберегти адресу виїзду для клінінгу прямо в ScheduledEvent
{"address": "вул. Незалежності 5, кв. 12", "floor": 3, "has_elevator": true}
```

Для повноцінного пошуку/фільтрації по таких полях — краще завести окрему таблицю.
