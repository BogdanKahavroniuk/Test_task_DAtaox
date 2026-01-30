

#  **Застосунок для періодичного скрапінгу платформи AutoRia**

# Cтруктура  кодової бази :

├── app/
│   ├── init.py
│   │
│   ├── main.py           
│   ├── config.py
│   ├── logging.py
│   │
│   ├── db.py
│   ├── models.py
│   ├── repository.py
│   │
│   ├── scheduler.py
│   │
│   ├── databroker/
│   │   ├── init.py
│   │   ├── base.py
│   │   └── postgres.py
│   │
│   ├── scraper/
│   │   ├── init.py
│   │   ├── listing.py
│   │   ├── detail.py
│   │   ├── parse.py
│   │   └── parser.py
│   │
│   └── utils/
│       ├── init.py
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

1. Працює як “вбудований cron”
1. Запускає задачі у заданий час:scrape_job — щоденний збір даних

   dump_job — щоденний дамп бази

### 2) Scraper (збір даних)

#### 2.1 Listing scraper (HTTP)

1. Асинхронно проходить усі сторінки результатів
1. Збирає URL кожного оголошення
1. Максимально швидкий (httpx + selectolax)

#### 2.2 Detail scraper (Playwright)

1. Заходить у кожну карточку авто
1. Збирає  всі обовʼязкові поля :
   1. title, price_usd
   1. odometer (нормалізація “тис.” → число)
   1. username
   1. phone_number (через JS-клік)
   1. image_url, images_count
   1. car_number, car_vin
1. Працює асинхронно, один браузер на весь run

### 3) Parser

1. Інкапсулює логіку парсингу однієї карточки
2. Передається у DataBrocker
3. Повертає нормалізований словник даних

### 4) DataBroker (PostgreSQL)

1. Єдиний шар доступу до БД
1. Реалізує:
1. 1. створення / оновлення записів
   2. видалення старих записів
   3. створення дампу БД
1. Гарантує відсутність дублів
1. Не знає нічого про HTML або сайт

### 5) База даних (PostgreSQL)

    Краще переробити потім як мінімум до 3 нормальної форми

| Поля бази даних:                                                                                      |
| ------------------------------------------------------------------------------------------------------------------ |
| url (рядок)                                                                                                   |
| title (рядок)                                                                                                 |
| price_usd (число)                                                                                             |
| odometer (число, потрібно перевести 95 тис. у 95000 і записати як число) |
| username (рядок)                                                                                              |
| phone_number (число, приклад структури: 38063……..)                                          |
| image_url (рядок)                                                                                             |
| images_count (число)                                                                                          |
| car_number (рядок)                                                                                            |
| car_vin (рядок)                                                                                               |
| datetime_found (дата збереження в базу                                                          |

### 6) Логування

Структуровані JSON-логи (structlog)

Кожна дія логуються через декоратор get_logh

* 1. start
  2. success (з тривалістю)
  3. fail (з traceback)
* Логи є для:

  1. скрапінгу
  2. створення записів
  3. видалення
  4. дампів БД

## Повний цикл роботи (1 день)

1. Scheduler запускає scrape_job
2. Збираються всі URL оголошень
3. Для кожного URL:
   1. парсер витягує дані
   2. DataBroker робить UPSERT у БД
4. Видаляються записи старші за N днів
5. У визначений час запускається dump
6. Створюється стиснений дамп PostgreSQL

# Інструкція для запуску застосунку десктопі (для Windows )  :

Вимоги : встановлений Docker Desktop , встановлений WSL ,  в біосі виставлений дорступ для віртуалізації 

1) cp .env.example .env
2) Запустити Docker engine
   1)Для PowerShell (запустити як адміністратор ):
   Get-Service "com.docker.service"
   Start-Service "com.docker.service"
   Get-Service "com.docker.service"
   2) перезапустити WSL :  wsl --shutdown
   Або заустити Docker Desktop
3) docker-compose up --build
