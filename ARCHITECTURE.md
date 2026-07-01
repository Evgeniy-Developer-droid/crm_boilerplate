# CRM Boilerplate — Архітектура

> Базовий документ, на основі якого генеруватиметься код бекенду. Описує абстрактне «ядро», спільне для всіх вертикалей, і патерн, за яким воно розширюється під конкретний бізнес.

## 1. Контекст і призначення

Це не SaaS-продукт, а **темплейт для форку**. Репозиторій клонується окремо під кожну CRM-вертикаль і дальше розвивається незалежно. Тому головна мета архітектури — не «підтримка багатьох тенантів в одній БД», а **максимальна перевикористовність ядра** при мінімальних правках під час форку.

Цільові вертикалі (для яких ядро має підійти без переписування):

1. CRM для барбершопів та б'юті-майстрів
2. CRM для клінінгових компаній
3. CRM для приватних репетиторів / мовних курсів
4. CRM для невеликих агентств нерухомості

## 2. Принципи проектування

- **Один бізнес на деплой.** `Organization` — це сама компанія (власник інстансу), а не tenant серед інших. Мультитенантності між різними компаніями в ядрі немає.
- **Абстрактні сутності замість вертикально-специфічних з самого початку.** Замість `Haircut`, `CleaningJob`, `Lesson`, `Listing` — спільні `Offering`, `ScheduledEvent`, `Deal`. Вертикальна специфіка додається через **1:1 detail-таблиці** і `JSONB`-поле `custom_attributes`, а не через переписування ядра.
- **Модульний моноліт.** Один процес, чіткі межі між доменними модулями (`app/modules/<domain>`), без передчасного розпаду на мікросервіси.
- **Vertical-шар як точка розширення, а не порожня абстракція.** В ядрі є каталог `app/verticals/`, куди при форку додається конкретика (роутери, detail-моделі, статус-машини) — без правок `app/core` і `app/modules`.
- **Без передчасних інтеграцій.** Платіжний шлюз, SMS-провайдер тощо підключаються через інтерфейс (порт) з мінімальною дефолтною реалізацією (лог/no-op), щоб вертикаль могла підставити свій провайдер пізніше без зміни доменного коду.

## 3. Технологічний стек

| Шар | Вибір | Причина |
|---|---|---|
| Мова / фреймворк | Python 3.12 + FastAPI | async, типізація через Pydantic, швидкий старт |
| ORM / міграції | SQLAlchemy 2.0 (async) + Alembic (async-режим, `run_migrations_online` через `AsyncEngine`) | стандарт для FastAPI-проєктів цього масштабу |
| Схеми / валідація | Pydantic v2 | нативно інтегровано з FastAPI |
| БД | PostgreSQL | реляційна модель, JSONB для гнучких атрибутів |
| Кеш / брокер / pub-sub | Redis | кеш, брокер для Celery, backend для websocket pub/sub |
| Фонові задачі / планувальник | Celery + Redis (broker & result backend) + Celery beat | нагадування, генерація повторюваних `ScheduledEvent`, розсилки; beat — для періодичних задач |
| Реалтайм | FastAPI WebSockets + Redis pub/sub | сповіщення персоналу, оновлення календаря наживо |
| Аутентифікація | JWT (access + refresh), RBAC за ролями | без сесій на сервері, легко масштабувати |
| Контейнеризація | Docker + два compose-файли: `docker-compose.yml` (prod-подібний) і `docker-compose.dev.yml` (локальна розробка) | однаковий запуск локально й на форках, окремо — зручний dev-цикл |
| Тести | pytest + pytest-asyncio + httpx.AsyncClient | стандарт для async FastAPI |
| Лінт / типи | ruff + mypy | швидко, мінімум конфігурації |

## 4. Структура каталогів

```
backend/
├── app/
│   ├── core/                  # наскрізні речі: config, db, security, exceptions, base-класи
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── security.py        # JWT, hashing, RBAC-залежності
│   │   ├── exceptions.py
│   │   └── base.py            # base SQLAlchemy/Pydantic класи (timestamps, custom_attributes тощо)
│   │
│   ├── modules/                # доменні модулі ядра, спільні для всіх вертикалей
│   │   ├── organizations/      # Organization, Branch
│   │   ├── users/               # User, Role
│   │   ├── clients/             # Client, Tag
│   │   ├── catalog/             # Offering (послуга/товар/лістинг)
│   │   ├── scheduling/          # ScheduledEvent, Resource, RecurrenceRule
│   │   ├── deals/                # Deal, PipelineStage
│   │   ├── billing/              # Invoice, Payment
│   │   ├── tasks/                 # Task (внутрішні нагадування персоналу)
│   │   ├── documents/             # File/Document
│   │   ├── notifications/         # NotificationTemplate, CommunicationLog, провайдери каналів
│   │   └── public_booking/        # неавторизований API самозапису клієнтів
│   │   # кожен модуль: models.py, schemas.py, repository.py, service.py, router.py, tests/
│   │
│   ├── verticals/               # точка розширення під конкретну CRM (наповнюється при форку)
│   │   └── example/              # шаблон-приклад: detail-модель + роутер + реєстрація
│   │
│   ├── workers/                  # celery_app.py, tasks.py, beat-розклад (нагадування, розсилки, реккаренти)
│   ├── websockets/                # connection manager, канали подій
│   └── main.py                    # збірка FastAPI app, підключення роутерів модулів і verticals
│
├── migrations/                    # alembic (async env.py), файли: {date}_{label}_{hash}.py
├── tests/                         # інтеграційні тести наскрізь модулів
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml         # api, worker, beat, postgres, redis — prod-подібний запуск
│   └── docker-compose.dev.yml     # те саме + hot-reload (volume mount), відкриті порти БД/Redis для дебагу
├── pyproject.toml
└── ARCHITECTURE.md
```

## 5. Доменна модель ядра

Усі сутності мають `id (UUID)`, `organization_id`, `created_at`, `updated_at`. Більшість — додатково `custom_attributes: JSONB` для розширення без міграцій.

### Organization
Сама компанія: `name`, `vertical_type` (enum: barbershop / cleaning / tutoring / real_estate — для форку фіксується одне значення), `country` (ISO 3166-1 alpha-2), `default_language` (ISO 639-1), `timezone`, `branding`, `settings: JSONB`.

### Branch (Location)
Філія/точка: `organization_id`, `name`, `address`, `country` (ISO 3166-1 alpha-2, за замовчуванням = `Organization.country`, але може відрізнятись для мереж у кількох країнах), `timezone`, `working_hours: JSONB`, `contact_phone`.

### User (персонал)
`branch_ids` (M2M), `email`, `password_hash`, `role` (Owner / Admin / Manager / Staff), `display_name`, `is_active`.

### Client (контакт)
`branch_id`, `full_name`, `phone`, `email`, `source` (lead source), `preferred_language` (ISO 639-1, nullable — за замовчуванням мова організації; визначає, яким `NotificationTemplate` користуватись при розсилці), `tags` (M2M Tag), `custom_attributes`.

### Offering (абстрактна «послуга/товар/лістинг»)
`branch_id`, `title`, `description`, `category`, `price`, `duration_minutes` (nullable — не всі offering мають тривалість), `status` (active/archived), `custom_attributes`.
Вертикаль додає 1:1 detail-таблицю: `BarbershopServiceDetails`, `CleaningServiceDetails`, `CourseDetails`, `PropertyListingDetails`.

### Resource
Те, що бронюється для виконання `ScheduledEvent`: найчастіше `User` (майстер/спеціаліст), іноді окрема сутність (кабінет, обладнання, команда прибиральників). `branch_id`, `resource_type`, `linked_user_id` (nullable), `name`.

### ScheduledEvent (абстрактний «запис/бронювання/візит»)
`branch_id`, `client_id`, `offering_id`, `resource_id`, `start_at`, `end_at`, `status` (pending/confirmed/completed/cancelled/no_show), `recurrence_rule` (nullable, для повторюваних подій — клінінг, регулярні уроки), `notes`, `custom_attributes`.

### Deal (CRM pipeline / опортьюніті)
Для вертикалей із довшим циклом продажу (нерухомість, продаж пакетів уроків): `client_id`, `pipeline_stage`, `value`, `assigned_to_user_id`, `expected_close_at`, `status` (open/won/lost).

### Invoice / Payment
`Invoice`: `client_id`, `scheduled_event_id` (nullable), `deal_id` (nullable), `line_items: JSONB`, `total`, `status` (draft/sent/paid/overdue).
`Payment`: `invoice_id`, `amount`, `method`, `paid_at`, `status`. Без інтеграції платіжного шлюзу зараз — `PaymentProvider` залишається інтерфейсом з no-op реалізацією, щоб вертикаль підключила LiqPay/Fondy/Stripe власним адаптером.

### Task
Внутрішні нагадування персоналу, не пов'язані напряму з клієнтським записом: `assigned_to_user_id`, `title`, `due_at`, `status`.

### Document
Файли, прив'язані до будь-якої сутності (`related_entity_type`, `related_entity_id`): фото до/після, договори, сертифікати.

### NotificationTemplate / CommunicationLog
`NotificationTemplate`: `channel` (email/sms/telegram/viber), `event_type` (booking_confirmed, reminder_24h, ...), `language` (ISO 639-1 — окремий шаблон на мову, вибір за `Client.preferred_language` → fallback на `Organization.default_language`), `body_template`.
`CommunicationLog`: фактично надіслані повідомлення — `channel`, `recipient`, `status` (sent/failed), `related_entity_id`.

## 6. Патерн розширення під вертикаль

Кожна вертикаль додає код лише в `app/verticals/<name>/`, не торкаючись `app/core` і `app/modules`:

- **Detail-моделі** — 1:1 FK до `Offering` / `ScheduledEvent` із полями, специфічними для бізнесу.
- **Власний роутер**, що монтується в `main.py` поруч із core-роутерами.
- **Власна статус-машина**, якщо стандартних статусів `ScheduledEvent`/`Deal` недостатньо.
- **Кастомні поля без нової таблиці** — через `custom_attributes` там, де не потрібні складні зв'язки чи валідація на рівні БД.

Приклад застосування на 4 цільові CRM:

| Вертикаль | Offering →                          | ScheduledEvent →            | Deal потрібен? | Специфічні поля |
|---|---|---|---|---|
| Барбершоп/б'юті | послуга (стрижка, манікюр) | візит до майстра | ні | алергії клієнта, спеціалізація майстра, бали лояльності |
| Клінінг | тип прибирання (стандарт/генеральне) | виїзд на адресу, з `recurrence_rule` | ні | адреса об'єкта, чек-лист, фото до/після (`Document`) |
| Репетитори / мовні курси | курс/урок (індивід./груповий) | урок, повторюваний за розкладом | так (пробний → оплачений) | пакет занять (баланс кредитів), відвідуваність, домашні завдання |
| Агентства нерухомості | лістинг (продаж/оренда) | перегляд об'єкта | так (лід → перегляд → угода) | адреса, площа, к-ть кімнат, комісія |

**Відкрита напруга в моделі:** `PropertyListingDetails` для нерухомості — це не «послуга з тривалістю», а каталожний об'єкт зі своїм життєвим циклом (active/reserved/sold/rented). `Offering.duration_minutes` для нього буде `null`, а основна логіка статусів живе в detail-таблиці, не в `Offering.status`. Це прийнятний компроміс: ядро лишається простим, вертикаль бере на себе складність свого домену.

## 7. API-дизайн

- REST, версіонування через префікс `/api/v1/`.
- Кожен core-модуль — свій набір ендпоінтів під `/api/v1/<module>`.
- `app/modules/public_booking/` — окремий неавторизований префікс `/api/v1/public/<branch_slug>/...` для віджета самозапису (вільні слоти, створення `ScheduledEvent` зі статусом `pending`). Жорстко обмежений rate-limit і валідація, бо без автентифікації.
- Vertical-роутери монтуються під `/api/v1/<vertical-specific-path>`.

## 8. Аутентифікація та авторизація

- JWT access (короткий TTL) + refresh (довший, ротується).
- Ролі ядра: `Owner`, `Admin`, `Manager`, `Staff`. Дозволи перевіряються через FastAPI-залежності (`require_role(...)`), а не через окрему таблицю permissions — для боілерплейту цього достатньо; вертикаль може розширити список ролей за потреби.
- Публічний booking API не має auth, але прив'язаний до `branch_slug` і захищений rate-limit на рівні Redis.

## 9. Фонові задачі та сповіщення

- **Celery-воркер** (окремий процес, той самий codebase) + **Celery beat** обробляють: відправку нагадувань (`reminder_24h`, `reminder_1h`), генерацію повторюваних `ScheduledEvent` з `recurrence_rule`, розсилку через канали. Redis — і broker, і result backend.
- **Канали сповіщень**: Email, SMS (адаптер під укр. провайдера, напр. TurboSMS), Telegram/Viber бот — кожен канал реалізує спільний інтерфейс `NotificationChannel.send(...)`, реєструється в `app/modules/notifications/providers/`.
- **WebSockets**: канал на персонал branch'у для live-оновлень календаря (нові записи, скасування) — через Redis pub/sub, щоб працювало і з кількома воркерами/інстансами api.

## 10. Мультилокаційність

`Branch` — сутність ядра з першого дня. Усі core-сутності (`User`, `Client`, `Offering`, `ScheduledEvent`, `Resource`) прив'язані до `branch_id`. Для вертикалі з одним офісом це просто означає один запис у `Branch` при ініціалізації — поведінка коду не змінюється.

## 11. Інфраструктура

- `docker-compose.yml`: сервіси `api`, `worker` (celery), `beat` (celery beat), `postgres`, `redis` — prod-подібний запуск (без bind-mount коду, образ збирається).
- `docker-compose.dev.yml`: ті самі сервіси + bind-mount `./app` для hot-reload (`uvicorn --reload`), відкриті назовні порти `postgres`/`redis` для підключення локальними клієнтами/дебагером.
- Конфігурація через `.env` (`pydantic-settings`), окремий `.env.dev` для дев-композу.
- Alembic-міграції — async (`AsyncEngine` у `env.py`), обов'язкові для кожної зміни моделі, окремо для core і для vertical-моделей (vertical migrations лежать у `app/verticals/<name>/migrations` і застосовуються поверх core). Неймінг файлів міграцій: `file_template = %%(year)d%%(month).2d%%(day).2d_%%(slug)s_%%(rev)s` → `{дата}_{лейбл}_{хеш}.py` (напр. `20260630_add_clients_table_a1b2c3d4.py`) — міграції природньо сортуються по даті і легко шукати по назві.
- CI (мінімум): lint (ruff), типи (mypy), тести (pytest) — додається пізніше, коли буде git-репозиторій.

## 12. План генерації коду (порядок)

**Поточний фокус: базові моделі та ендпоінти ядра.** Notifications/Celery-логіка, websockets, vertical-приклад і деталі білінгу відкладені на наступні ітерації — зараз піднімається лише інфраструктурний каркас під них (сервіси в docker-compose, порожній celery_app), без бізнес-логіки задач.

1. Інфраструктура: `docker-compose.yml` + `docker-compose.dev.yml` (api, worker, beat, postgres, redis), `pyproject.toml`, `.env`/`.env.dev`.
2. `app/core` — config, async db session, security/JWT, base-класи (timestamps, custom_attributes), exception handlers.
3. Alembic — async `env.py`, `file_template` під `{дата}_{лейбл}_{хеш}`, перша міграція (порожня/base).
4. `app/modules/organizations`, `users`, `clients` — моделі + CRUD-ендпоінти + auth (JWT).
5. `app/modules/catalog`, `scheduling` (+ `Resource`) — моделі + CRUD-ендпоінти (серце CRM: offering + bookings).
6. `app/modules/deals`, `billing` — базові моделі + CRUD-ендпоінти (без бізнес-логіки воркфлоу).
7. *(пізніше)* `app/modules/tasks`, `app/modules/documents`, `app/modules/public_booking`, `app/modules/notifications` + `app/workers` (celery-задачі), `app/websockets`, `app/verticals/example`, CI.

## 13. Git-флоу та деплой

- **Гілкова модель:** без `develop`/`release` — спрощено, все йде в `master`. Feature-гілки (`feature/...`) для роботи в процесі, мерж у `master` напряму; `master` завжди deployable.
- **Середовище:** одне — `prod`. Staging не заводимо на цьому етапі.
- **Деплой:** по SSH на сервер, автентифікація логін + пароль (не SSH-ключі).
  - ⚠️ Пароль-автентифікація по SSH вразливіша до brute-force, ніж ключі. Якщо сервер дивиться в публічний інтернет — варто хоча б обмежити доступ через `fail2ban`/firewall чи non-standard port. Лишаю як зафіксовано, бо це свідомий вибір на цьому етапі.
  - Кроки деплою: підключення по SSH → `git pull origin master` на сервері → `docker compose -f docker-compose.yml up -d --build` → `alembic upgrade head` всередині контейнера `api`.
  - Креденшіали (хост, логін, пароль) зберігаються поза репозиторієм (`.env`-файл на сервері або CI-секрети), у `git` не комітяться.

## 14. Відкриті питання (вирішити перед/під час генерації)

- Чи потрібен окремий рівень дозволів (permissions) тонший за 4 ролі, чи вистачить ролей на старті.
- Формат `recurrence_rule` — власний JSON чи RFC 5545 (iCal RRULE).
- Чи `Resource` завжди = `User`, чи варто одразу ввести `resource_type` enum (room/equipment/team) навіть якщо перші вертикалі його не використовують.
