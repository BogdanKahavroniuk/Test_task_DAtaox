# Cтруктура  кодової бази :

├── app/
│   ├── __init__.py
│   │
│   ├── main.py                 # entrypoint, запуск scheduler
│   ├── config.py               # .env налаштування
│   ├── logging.py              # setup_logging + get_log decorator
│   │
│   ├── db.py                   # SQLAlchemy async engine/session
│   ├── models.py               # ORM модель Car
│   ├── repository.py           # upsert_car (ON CONFLICT)
│   │
│   ├── scheduler.py            # APScheduler jobs (scrape, dump, cleanup)
│   │
│   ├── databroker/
│   │   ├── __init__.py
│   │   ├── base.py             # DataBroker ABC + CarParser protocol
│   │   └── postgres.py         # PostgresDataBroker implementation
│   │
│   ├── scraper/
│   │   ├── __init__.py
│   │   ├── listing.py          # збір URL оголошень (httpx + selectolax)
│   │   ├── detail.py           # Playwright-скрапінг карточки авто
│   │   ├── parse.py            # парсинг/нормалізація полів
│   │   └── parser.py           # AutoRiaCarParser (implements CarParser)
│   │
│   └── utils/
│       ├── __init__.py
│
├── dumps/
│   └── .gitkeep
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── README.md
└── .gitignore

# Логіка роботи:

### 1) Scheduler (APScheduler)

* Працює як “вбудований cron”
* Запускає задачі у заданий час:
  * **scrape_job** — щоденний збір даних
  * **dump_job** — щоденний дамп бази

### 2) Scraper (збір даних)

#### 2.1 Listing scraper (HTTP, без JS)

* Асинхронно проходить **усі сторінки результатів**
* Збирає **URL кожного оголошення**
* Максимально швидкий (httpx + selectolax)

#### 2.2 Detail scraper (Playwright)

* Заходить у **кожну карточку авто**
* Збирає  **всі обовʼязкові поля** :
  * title, price_usd
  * odometer (нормалізація “тис.” → число)
  * username
  * phone_number (через JS-клік)
  * image_url, images_count
  * car_number, car_vin
* Працює асинхронно, **один браузер на весь run**

### 3) Parser

* Інкапсулює логіку парсингу однієї карточки
* Передається у `DataBroker`
* Повертає **нормалізований словник даних**

### 4) DataBroker (PostgreSQL)

* Єдиний шар доступу до БД
* Реалізує:
  * **створення / оновлення записів** (UPSERT по `url`)
  * **видалення старих записів** за `datetime_found`
  * **створення дампу БД** (`pg_dump`)
* Гарантує **відсутність дублів**
* Не знає нічого про HTML або сайт

### 5) База даних (PostgreSQL)

* Таблиця `cars`
* Унікальність по `url`
* `datetime_found` — час фіксації запису
* Асинхронна робота через SQLAlchemy + asyncpg

### 6) Логування


Структуровані JSON-логи (structlog)


Кожна дія логуються через декоратор `@get_log`:

* 1. start
  2. success (з тривалістю)
  3. fail (з traceback)
* Логи є для:

  1. скрапінгу
  2. створення записів
  3. видалення
  4. дампів БД

## Повний цикл роботи (1 день)

1. Scheduler запускає `scrape_job`
2. Збираються всі URL оголошень
3. Для кожного URL:
   * парсер витягує дані
   * DataBroker робить UPSERT у БД
4. Видаляються записи старші за N днів
5. У визначений час запускається `dump_job`
6. Створюється стиснений дамп PostgreSQL


# Інструкція для запуску застосунку :

1) cp .env.example .env
2) Запустити Docker engine
   1)_=Для PowerShell (запустити як адміністратор ):
   Get-Service "com.docker.service"
   Start-Service "com.docker.service"
   Get-Service "com.docker.service"
   2) перезапустити WSL :  wsl --shutdown
   Або заустити Docker Desktop
3) docker-compose up --build
