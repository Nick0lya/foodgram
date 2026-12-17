# Foodgram — сервис рецептов
[![Foodgram CI/CD](https://github.com/Nick0lya/foodgram/actions/workflows/main.yml/badge.svg)](https://github.com/Nick0lya/foodgram/actions/workflows/main.yml)

**Foodgram** — веб-приложение для публикации и хранения рецептов. Пользователи могут создавать рецепты, добавлять их в избранное и список покупок, подписываться на других авторов и скачивать сводный список ингредиентов.

Проект выполнен в рамках курса **Python-разработчик** от Яндекс Практикума.

**Демо:** [<https://foodgram-nick.duckdns.org>](https://foodgram-nick.duckdns.org)

---

## Возможности

- Регистрация, вход по email, JWT-аутентификация
- Публикация рецептов с фото, списком ингредиентов и временем приготовления
- Избранное и корзина покупок с агрегацией ингредиентов
- Подписки на авторов с лентой их рецептов
- Загрузка аватара пользователя
- Короткие ссылки на рецепты (base62)
- API-документация в формате Redoc
- Полная контейнеризация (Docker Compose)
- Автоматический CI/CD через GitHub Actions
- Автотесты: 155 pytest + 222 Postman

---

## Технологии

**Backend:**
- Python 3.10 / 3.11 / 3.12
- Django 5.1 + Django REST Framework 3.15
- djoser + SimpleJWT (аутентификация)
- django-filter
- PostgreSQL 15
- Gunicorn

**Frontend:**
- React 18

**Инфраструктура:**
- Docker + Docker Compose
- Nginx (проксирование и статики, и reverse-proxy)
- GitHub Actions (CI/CD)
- Let's Encrypt (HTTPS через certbot)

---

## Структура проекта
```
foodgram/
│
├── .github/workflows/ # CI/CD
│
├── backend/ # Django-приложение
│ ├── foodgram_project/ # настройки проекта
│ ├── api/ # приложение api
│ ├── recipes/ # приложение рецептов
│ ├── tests/ # pytest-тесты (156 тестов)
│ ├── Dockerfile
│ ├── manage.py
│ └── requirements.txt
│
├── frontend/ # React-приложение
│ ├── public
│ ├── src
│ └── Dockerfile
│
├── infra/ # конфигурация для сервера
│ ├── docker-compose.production.yml
│ ├── nginx.conf
│ └── .env.example
│
├── data/ # справочники (ингредиенты, теги)
├── docs/ # API-документация (Redoc)
├── postman_collection/ # коллекция Postman (222 теста)
└── scripts/ # вспомогательные скрипты (smoke-test)
```

---

## Локальный запуск

### 1. Клонировать репозиторий
    ```Bash
    git clone https://github.com/Nick0lya/foodgram.git
    cd foodgram
    ```

### 2. Создать .env в папке infra/
    ```Bash
    cp infra/.env.example infra/.env
    # отредактировать SECRET_KEY, пароли БД и т.д.
    ```

### 3. Запустить стек
    ```Bash
    cd infra
    docker compose up -d
    ```

***При выполнении этой команды контейнер frontend, описанный в docker-compose.yml, подготовит файлы, необходимые для работы фронтенд-приложения, а затем прекратит свою работу.***


### 4. Инициализация БД
    ```Bash
    docker compose exec backend python manage.py migrate
    docker compose exec backend python manage.py createsuperuser
    docker compose exec backend python manage.py load_tags
    docker compose exec backend python manage.py load_ingredients
    ```

Сайт откроется на [http://localhost](http://localhost),  
админка — на [http://localhost/admin/](http://localhost/admin/),  
спецификация API — на [http://localhost/api/docs/](http://localhost/api/docs/).  

---

## Деплой на сервер
Проект развёрнут на VPS через GitHub Actions. Схема:

    Internet → внешний nginx (HTTPS, DuckDNS)
                ↓
            foodgram-proxy (Docker, 127.0.0.1:8080)
                ↓
            foodgram-backend (gunicorn) + foodgram-db (PostgreSQL)

### 1. Клонировать репозиторий
    ```Bash
    git clone https://github.com/Nick0lya/foodgram.git ~/foodgram
    cd foodgram
    ```

**Подготовка сервера (один раз)**
### 2. Создать каталог и .env

### 3. Настройка GitHub Secrets
    Secret              Значение
    DOCKER_USERNAME     логин Docker Hub
    DOCKER_PASSWORD     Access Token Docker Hub
    HOST                IP сервера
    USER                SSH-пользователь
    SSH_KEY             приватный SSH-ключ
    TELEGRAM_TO         chat ID для уведомлений
    TELEGRAM_TOKEN      токен Telegram-бота

    После push в ветку main GitHub Actions автоматически:
    Прогонит pytest на Python 3.10, 3.11 и 3.12
    Соберёт и запушит образы в Docker Hub
    Скопирует конфиги на сервер и перезапустит контейнеры
    Отправит уведомление в Telegram

## Тестирование
### Pytest (155 тестов)
    ```Bash
    cd backend
    pip install -r requirements-dev.txt
    pytest -q
    ```

### Postman (222 теста)
    Импорт коллекции из postman_collection/foodgram.postman_collection.json.
    Переменные окружения:
    baseUrl — адрес сайта
    username, password — учётные данные тестовых пользователей

### Smoke-тест (end-to-end сценарий)
    pip install requests
    BASE_URL=https://foodgram-nick.duckdns.org python scripts/smoke_test.py

    Проверяет: регистрация → вход → аватар → CRUD рецептов с фото → права доступа → избранное → корзина → подписки → удаление.


## API
Документация: [https://foodgram-nick.duckdns.org/api/docs/](https://foodgram-nick.duckdns.org/api/docs/)

Основные эндпоинты:
- `GET/POST /api/users/` — пользователи
- `POST /api/auth/token/login/` — получение JWT
- `GET/POST /api/recipes/` — рецепты
- `POST /api/recipes/{id}/favorite/` — избранное
- `POST /api/recipes/{id}/shopping_cart/` — корзина
- `GET /api/recipes/download_shopping_cart/` — список покупок
- `POST /api/users/{id}/subscribe/` — подписка

## Автор
[Nick0lya](mailto:Nick0lya@mail.ru)  
Репозиторий: [https://github.com/Nick0lya/foodgram](https://github.com/Nick0lya/foodgram)
