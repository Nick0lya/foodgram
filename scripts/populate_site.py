"""Скрипт наполнения сайта тестовыми данными через API.

Регистрирует 3 знаменитостей и создаёт 15 рецептов от их имени.
Запускается локально, работает против любого URL (локального или продакшн).
"""

import base64
import os
import struct
import zlib

import requests

BASE_URL = os.getenv(
    "BASE_URL", "https://foodgram-nick.duckdns.org"
).rstrip("/")
TIMEOUT = 15

# --- Пользователи ----------------------------------------------------------
USERS = [
    {
        "username": "albert_e",
        "first_name": "Альберт",
        "last_name": "Эйнштейн",
        "email": "albert@physics.com",
        "password": "E=mc2_1879",
    },
    {
        "username": "yuri_g",
        "first_name": "Юрий",
        "last_name": "Гагарин",
        "email": "yuri@space.com",
        "password": "Poyekhali_1961",
    },
    {
        "username": "vld_z",
        "first_name": "Владимир",
        "last_name": "Жириновский",
        "email": "vld@ldpr.com",
        "password": "SlushayteMenya_1946",
    },
]

# --- Рецепты ---------------------------------------------------------------
# Теги и ингредиенты подставляются динамически по slug/name.

RECIPES = [
    {
        "name": "Классический борщ",
        "text": (
            "Сварите бульон. Обжарьте свеклу с морковью и луком. "
            "Добавьте картофель, зажарку и капусту. Варите до готовности."
        ),
        "cooking_time": 120,
        "tags": ["lunch"],
        "ingredients": [
            {"name": "свекла", "amount": 300},
            {"name": "морковь", "amount": 100},
            {"name": "лук репчатый", "amount": 100},
            {"name": "соль", "amount": 5},
        ],
        "author": "albert_e",
    },
    {
        "name": "Тонкие блинчики",
        "text": (
            "Смешайте яйца, сахар и соль. Добавьте молоко и муку. "
            "Жарьте на раскаленной сковороде с двух сторон."
        ),
        "cooking_time": 40,
        "tags": ["breakfast"],
        "ingredients": [
            {"name": "яйца куриные", "amount": 2},
            {"name": "мука", "amount": 200},
            {"name": "сахар", "amount": 30},
            {"name": "молоко", "amount": 500},
            {"name": "масло подсолнечное", "amount": 30},
        ],
        "author": "yuri_g",
    },
    {
        "name": "Салат Цезарь",
        "text": (
            "Обжарьте куриное филе и сухарики. Нарвите салат айсберг. "
            "Полейте соусом Цезарь и посыпьте пармезаном."
        ),
        "cooking_time": 30,
        "tags": ["lunch", "salad"],
        "ingredients": [
            {"name": "куриное филе", "amount": 300},
            {"name": "салат романо", "amount": 150},
            {"name": "сыр пармезан", "amount": 50},
            {"name": "соус цезарь", "amount": 30},
        ],
        "author": "vld_z",
    },
    {
        "name": "Паста Карбонара",
        "text": (
            "Отварите спагетти. Обжарьте бекон. Смешайте яйца с пармезаном. "
            "Соедините горячую пасту с беконом и яичной смесью."
        ),
        "cooking_time": 25,
        "tags": ["dinner", "italian"],
        "ingredients": [
            {"name": "спагетти", "amount": 200},
            {"name": "бекон", "amount": 100},
            {"name": "яйца куриные", "amount": 2},
            {"name": "сыр пармезан", "amount": 50},
        ],
        "author": "albert_e",
    },
    {
        "name": "Салат Оливье",
        "text": (
            "Отварите картофель, морковь и яйца. Нарежьте кубиками "
            "овощи, яйца, колбасу и огурцы. Заправьте майонезом."
        ),
        "cooking_time": 60,
        "tags": ["lunch", "russian"],
        "ingredients": [
            {"name": "картофель", "amount": 200},
            {"name": "морковь", "amount": 150},
            {"name": "яйца куриные", "amount": 3},
            {"name": "колбаса вареная", "amount": 200},
            {"name": "огурцы соленые", "amount": 150},
        ],
        "author": "yuri_g",
    },
    {
        "name": "Домашние сырники",
        "text": (
            "Смешайте творог, яйцо, сахар и муку. Сформируйте шайбочки. "
            "Обжарьте на сковороде до румяной корочки."
        ),
        "cooking_time": 30,
        "tags": ["breakfast"],
        "ingredients": [
            {"name": "творог", "amount": 400},
            {"name": "яйца куриные", "amount": 1},
            {"name": "сахар", "amount": 30},
            {"name": "мука", "amount": 50},
        ],
        "author": "vld_z",
    },
    {
        "name": "Греческий салат",
        "text": (
            "Нарежьте крупными кубиками помидоры, огурцы и перец. Добавьте "
            "маслины и фету. Заправьте оливковым маслом."
        ),
        "cooking_time": 15,
        "tags": ["lunch", "mediterranean"],
        "ingredients": [
            {"name": "помидоры", "amount": 200},
            {"name": "огурцы", "amount": 150},
            {"name": "перец болгарский", "amount": 100},
            {"name": "сыр фета", "amount": 100},
        ],
        "author": "albert_e",
    },
    {
        "name": "Домашние пельмени",
        "text": (
            "Замесите тесто. Приготовьте фарш с луком. Раскатайте тесто, "
            "вырежьте кружки, положите начинку и залепите."
        ),
        "cooking_time": 90,
        "tags": ["dinner", "russian"],
        "ingredients": [
            {"name": "мука", "amount": 400},
            {"name": "яйца куриные", "amount": 1},
            {"name": "говядина", "amount": 500},
            {"name": "лук репчатый", "amount": 100},
        ],
        "author": "yuri_g",
    },
    {
        "name": "Тирамису",
        "text": (
            "Взбейте маскарпоне с желтками и сахаром. Отдельно взбейте "
            "белки. Обмакните савоярди в кофе и выложите слоями."
        ),
        "cooking_time": 45,
        "tags": ["dessert", "italian"],
        "ingredients": [
            {"name": "маскарпоне", "amount": 250},
            {"name": "яйца куриные", "amount": 3},
            {"name": "сахар", "amount": 100},
            {"name": "печенье савоярди", "amount": 200},
        ],
        "author": "vld_z",
    },
    {
        "name": "Куриный суп с лапшой",
        "text": (
            "Сварите куриный бульон. Добавьте картофель и морковь. "
            "За 10 минут до готовности — лапшу и зелень."
        ),
        "cooking_time": 60,
        "tags": ["lunch", "soup"],
        "ingredients": [
            {"name": "куриное филе", "amount": 400},
            {"name": "картофель", "amount": 200},
            {"name": "морковь", "amount": 100},
            {"name": "лапша", "amount": 100},
        ],
        "author": "albert_e",
    },
    {
        "name": "Гуляш из говядины",
        "text": (
            "Обжарьте говядину. Добавьте лук и морковь. Залейте бульоном, "
            "добавьте томатную пасту и тушите 1.5 часа."
        ),
        "cooking_time": 120,
        "tags": ["dinner"],
        "ingredients": [
            {"name": "говядина", "amount": 500},
            {"name": "лук репчатый", "amount": 150},
            {"name": "морковь", "amount": 100},
            {"name": "томатная паста", "amount": 50},
        ],
        "author": "yuri_g",
    },
    {
        "name": "Шарлотка с яблоками",
        "text": (
            "Взбейте яйца с сахаром. Вмешайте муку. Яблоки нарежьте "
            "дольками. Выложите в форму, залейте тестом и выпекайте 40 минут."
        ),
        "cooking_time": 60,
        "tags": ["dessert", "bakery"],
        "ingredients": [
            {"name": "яйца куриные", "amount": 4},
            {"name": "сахар", "amount": 150},
            {"name": "мука", "amount": 150},
            {"name": "яблоки", "amount": 400},
        ],
        "author": "vld_z",
    },
    {
        "name": "Рис с овощами",
        "text": (
            "Обжарьте лук и морковь. Добавьте промытый рис, залейте "
            "водой 1:2. Посолите и тушите под крышкой."
        ),
        "cooking_time": 35,
        "tags": ["lunch", "side-dish"],
        "ingredients": [
            {"name": "рис", "amount": 200},
            {"name": "лук репчатый", "amount": 100},
            {"name": "морковь", "amount": 100},
            {"name": "соль", "amount": 5},
        ],
        "author": "albert_e",
    },
    {
        "name": "Винегрет",
        "text": (
            "Отварите свеклу, картофель и морковь. Нарежьте кубиками. "
            "Добавьте горошек и капусту. Заправьте маслом."
        ),
        "cooking_time": 60,
        "tags": ["lunch", "salad"],
        "ingredients": [
            {"name": "картофель", "amount": 150},
            {"name": "морковь", "amount": 150},
            {"name": "свекла", "amount": 150},
            {"name": "горошек зеленый", "amount": 100},
        ],
        "author": "yuri_g",
    },
    {
        "name": "Пышные панкейки",
        "text": (
            "Смешайте сухие ингредиенты. Отдельно взбейте молоко с яйцом "
            "и маслом. Соедините и жарьте на сухой сковороде."
        ),
        "cooking_time": 25,
        "tags": ["breakfast"],
        "ingredients": [
            {"name": "мука", "amount": 200},
            {"name": "молоко", "amount": 250},
            {"name": "яйца куриные", "amount": 1},
            {"name": "сахар", "amount": 30},
        ],
        "author": "vld_z",
    },
]


# --- Вспомогательные функции ----------------------------------------------
def make_png(width=1, height=1, rgb=(255, 100, 50)):
    """Генерирует минимальный PNG заданного цвета."""
    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def png_data_uri(rgb=(255, 100, 50)):
    """Возвращает data URI для PNG."""
    return "data:image/png;base64," + base64.b64encode(
        make_png(rgb=rgb)
    ).decode()


def api(method, path, **kwargs):
    """Выполняет HTTP-запрос к API."""
    kwargs.setdefault("timeout", TIMEOUT)
    url = f"{BASE_URL}{path}"
    return requests.request(method, url, **kwargs)


def headers(token):
    """Заголовки авторизации."""
    return {"Authorization": f"Token {token}"}


# --- Основной сценарий ----------------------------------------------------
def main():
    print(f"\n🍽  Наполнение сайта {BASE_URL}\n")

    # 1. Загружаем справочники (теги и ингредиенты)
    print("📚 Загружаем справочники...")
    tags_resp = api("GET", "/api/tags/").json()
    tags_by_slug = {t["slug"]: t["id"] for t in tags_resp}
    print(f"   Найдено тегов: {len(tags_by_slug)}")

    ings_resp = api("GET", "/api/ingredients/").json()
    # API может быть с пагинацией — собираем все страницы
    all_ings = list(ings_resp) if isinstance(
        ings_resp, list) else ings_resp.get("results", [])
    ings_by_name = {
        i["name"].strip().lower(): i["id"] for i in all_ings
    }
    print(f"   Найдено ингредиентов: {len(ings_by_name)}\n")

    # 2. Регистрируем пользователей
    print("👤 Регистрируем пользователей...")
    tokens = {}
    for user_data in USERS:
        # Регистрация
        r = api("POST", "/api/users/", json=user_data)
        if r.status_code == 201:
            print(f"   ✅ Создан: {user_data['username']}")
        elif r.status_code == 400:
            print(f"   ⚠️  Уже существует: {user_data['username']}")
        else:
            print(f"   ❌ Ошибка для {user_data['username']}: {r.text[:150]}")
            continue

        # Получение токена
        r = api("POST", "/api/auth/token/login/", json={
            "email": user_data["email"],
            "password": user_data["password"],
        })
        if r.status_code == 200:
            tokens[user_data["username"]] = r.json()["auth_token"]
        else:
            print(
                f"   ❌ Не удалось получить токен для {user_data['username']}")

    if not tokens:
        print("\n❌ Нет ни одного токена. Прерываю.")
        return

    print(f"   Получено токенов: {len(tokens)}\n")

    # 3. Создаём рецепты
    print("🍲 Создаём рецепты...")
    created = 0
    skipped = 0
    errors = 0

    for recipe in RECIPES:
        author = recipe["author"]
        if author not in tokens:
            print(
                f"   ⚠️  Пропуск '{recipe['name']}': нет токена для {author}")
            continue

        # Преобразуем slug тегов в id
        tag_ids = []
        for slug in recipe["tags"]:
            if slug in tags_by_slug:
                tag_ids.append(tags_by_slug[slug])
            else:
                print(f"   ⚠️  Тег '{slug}' не найден для '{recipe['name']}'")

        # Преобразуем названия ингредиентов в id
        ingredient_items = []
        for ing in recipe["ingredients"]:
            ing_key = ing["name"].strip().lower()
            if ing_key in ings_by_name:
                ingredient_items.append({
                    "id": ings_by_name[ing_key],
                    "amount": ing["amount"],
                })
            else:
                print(
                    f"   ⚠️  Ингредиент '{ing['name']}' не найден "
                    f"для '{recipe['name']}'"
                )

        if not tag_ids or not ingredient_items:
            print(f"   ❌ Недостаточно данных для '{recipe['name']}'")
            errors += 1
            continue

        payload = {
            "ingredients": ingredient_items,
            "tags": tag_ids,
            "image": png_data_uri(),
            "name": recipe["name"],
            "text": recipe["text"],
            "cooking_time": recipe["cooking_time"],
        }

        r = api(
            "POST",
            "/api/recipes/",
            headers=headers(tokens[author]),
            json=payload,
        )

        if r.status_code == 201:
            print(f"   ✅ {recipe['name']} (автор: {author})")
            created += 1
        elif r.status_code == 400 and "уже существует" in r.text.lower():
            print(f"   ⚠️  Уже есть: {recipe['name']}")
            skipped += 1
        else:
            print(f"   ❌ {recipe['name']}: {r.status_code} {r.text[:150]}")
            errors += 1

    print("\n📊 Итого:")
    print(f"   ✅ Создано рецептов: {created}")
    print(f"   ⚠️  Пропущено: {skipped}")
    print(f"   ❌ Ошибок: {errors}")
    print(f"   👤 Пользователей с токенами: {len(tokens)}\n")


if __name__ == "__main__":
    main()
