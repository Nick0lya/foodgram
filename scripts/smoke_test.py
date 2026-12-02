"""Smoke-тест для Foodgram.

Проверяет основные пользовательские сценарии против работающего сайта:
регистрация, вход, аватар, CRUD рецептов, избранное, корзина, подписки.
"""

import base64
import os
import struct
import sys
import uuid
import zlib
from dataclasses import dataclass, field

import requests

BASE_URL = os.getenv(
    "BASE_URL", "https://foodgram-nick.duckdns.org"
).rstrip("/")
TIMEOUT = 15


def make_png(width=1, height=1, rgb=(255, 0, 0)):
    """Генерирует минимальный PNG-файл заданного цвета."""
    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(
        ">IIBBBBB", width, height, 8, 2, 0, 0, 0
    )
    raw = b"".join(
        b"\x00" + bytes(rgb) * width for _ in range(height)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def png_data_uri(rgb=(255, 0, 0)):
    """Возвращает data URI для PNG-изображения заданного цвета."""
    encoded = base64.b64encode(make_png(rgb=rgb)).decode()
    return f"data:image/png;base64,{encoded}"


@dataclass
class TestUser:
    """Тестовый пользователь для smoke-теста."""

    username: str
    email: str
    password: str
    first_name: str = "Тест"
    last_name: str = "Тестов"
    token: str = ""
    id: int = 0

    @property
    def headers(self):
        """Возвращает заголовки авторизации для запросов."""
        return {"Authorization": f"Token {self.token}"}


@dataclass
class SmokeTest:
    """Класс для запуска smoke-теста против работающего сайта."""

    base_url: str = BASE_URL
    passed: int = 0
    failed: int = 0
    errors: list = field(default_factory=list)
    tags: list = field(default_factory=list)
    ingredients: list = field(default_factory=list)

    def api(self, method, path, **kwargs):
        """Выполняет HTTP-запрос к API."""
        kwargs.setdefault("timeout", TIMEOUT)
        url = f"{self.base_url}{path}"
        return requests.request(method, url, **kwargs)

    def step(self, name):
        """Декоратор для шагов теста с обработкой ошибок."""
        def decorator(func):
            def wrapper():
                try:
                    func()
                    self.passed += 1
                    print(f"  ✅ {name}")
                except AssertionError as e:
                    self.failed += 1
                    err_msg = str(e) if str(e) else "Assertion failed"
                    self.errors.append((name, err_msg))
                    print(f"  ❌ {name}: {err_msg}")
                except Exception as e:
                    self.failed += 1
                    err_msg = f"{type(e).__name__}: {e}"
                    self.errors.append((name, err_msg))
                    print(f"  💥 {name}: {err_msg}")

            return wrapper

        return decorator

    def run(self):
        """Запускает все шаги smoke-теста."""
        print(f"\n🚀 Smoke-тест против {self.base_url}\n")

        suffix = uuid.uuid4().hex[:6]
        user_a = TestUser(
            username=f"smoke_a_{suffix}",
            email=f"smoke_a_{suffix}@example.com",
            password="Str0ngPass!2026",
        )
        user_b = TestUser(
            username=f"smoke_b_{suffix}",
            email=f"smoke_b_{suffix}@example.com",
            password="Str0ngPass!2026",
        )

        @self.step("Регистрация и вход пользователя A")
        def setup_user_a():
            r = self.api(
                "POST",
                "/api/users/",
                json={
                    "email": user_a.email,
                    "username": user_a.username,
                    "password": user_a.password,
                    "first_name": user_a.first_name,
                    "last_name": user_a.last_name,
                },
            )
            assert r.status_code == 201, (
                f"status={r.status_code} body={r.text[:200]}"
            )
            user_a.id = r.json()["id"]
            r = self.api(
                "POST",
                "/api/auth/token/login/",
                json={
                    "email": user_a.email,
                    "password": user_a.password,
                },
            )
            assert r.status_code == 200
            user_a.token = r.json()["auth_token"]

        @self.step("Регистрация и вход пользователя B")
        def setup_user_b():
            r = self.api(
                "POST",
                "/api/users/",
                json={
                    "email": user_b.email,
                    "username": user_b.username,
                    "password": user_b.password,
                    "first_name": user_b.first_name,
                    "last_name": user_b.last_name,
                },
            )
            assert r.status_code == 201
            user_b.id = r.json()["id"]
            r = self.api(
                "POST",
                "/api/auth/token/login/",
                json={
                    "email": user_b.email,
                    "password": user_b.password,
                },
            )
            assert r.status_code == 200
            user_b.token = r.json()["auth_token"]

        setup_user_a()
        setup_user_b()

        @self.step("GET /api/users/me/ возвращает данные")
        def me():
            r = self.api(
                "GET", "/api/users/me/", headers=user_a.headers
            )
            assert r.status_code == 200
            assert r.json()["email"] == user_a.email

        me()

        @self.step("Загрузка аватара пользователя A")
        def upload_avatar():
            r = self.api(
                "PUT",
                "/api/users/me/avatar/",
                headers=user_a.headers,
                json={"avatar": png_data_uri(rgb=(0, 128, 255))},
            )
            assert r.status_code == 200, (
                f"status={r.status_code} body={r.text[:200]}"
            )
            avatar_url = r.json()["avatar"]
            assert avatar_url and (
                avatar_url.startswith("http")
                or avatar_url.startswith("/media/")
            ), f"Неверный формат avatar: {avatar_url}"

        upload_avatar()

        @self.step("Загрузка справочников (теги и ингредиенты)")
        def load_catalogs():
            r_tags = self.api("GET", "/api/tags/")
            assert (
                r_tags.status_code == 200
                and isinstance(r_tags.json(), list)
                and len(r_tags.json()) > 0
            )
            self.tags = r_tags.json()

            r_ings = self.api("GET", "/api/ingredients/")
            assert (
                r_ings.status_code == 200
                and isinstance(r_ings.json(), list)
                and len(r_ings.json()) > 0
            )
            self.ingredients = r_ings.json()

        load_catalogs()

        recipe_id = None

        @self.step("Создание рецепта с фото")
        def create_recipe():
            nonlocal recipe_id
            payload = {
                "ingredients": [
                    {"id": self.ingredients[0]["id"], "amount": 100},
                    {"id": self.ingredients[1]["id"], "amount": 2},
                ],
                "tags": [self.tags[0]["id"]],
                "image": png_data_uri(rgb=(255, 100, 0)),
                "name": "Дымный тест: борщ",
                "text": "Варить 40 минут",
                "cooking_time": 40,
            }
            r = self.api(
                "POST",
                "/api/recipes/",
                headers=user_a.headers,
                json=payload,
            )
            assert r.status_code == 201, (
                f"status={r.status_code} body={r.text[:300]}"
            )
            recipe_id = r.json()["id"]

        create_recipe()

        @self.step("Получение рецепта по id")
        def get_recipe():
            r = self.api("GET", f"/api/recipes/{recipe_id}/")
            assert r.status_code == 200
            assert r.json()["name"] == "Дымный тест: борщ"

        get_recipe()

        @self.step("Редактирование рецепта (PUT)")
        def update_recipe():
            payload = {
                "ingredients": [
                    {"id": self.ingredients[0]["id"], "amount": 250},
                ],
                "tags": [self.tags[0]["id"]],
                "image": png_data_uri(rgb=(0, 200, 0)),
                "name": "Дымный тест: борщ (обновлён)",
                "text": "Варить 60 минут",
                "cooking_time": 60,
            }
            r = self.api(
                "PUT",
                f"/api/recipes/{recipe_id}/",
                headers=user_a.headers,
                json=payload,
            )
            assert r.status_code == 200, (
                f"status={r.status_code} body={r.text[:300]}"
            )

        update_recipe()

        @self.step("Пользователь B не может редактировать (403)")
        def forbidden_edit():
            r = self.api(
                "PUT",
                f"/api/recipes/{recipe_id}/",
                headers=user_b.headers,
                json={
                    "ingredients": [
                        {"id": self.ingredients[0]["id"], "amount": 1},
                    ],
                    "tags": [self.tags[0]["id"]],
                    "image": png_data_uri(),
                    "name": "Хак",
                    "text": "Хак",
                    "cooking_time": 1,
                },
            )
            assert r.status_code == 403, f"status={r.status_code}"

        forbidden_edit()

        @self.step("Добавление рецепта в избранное и корзину")
        def add_relations():
            r_fav = self.api(
                "POST",
                f"/api/recipes/{recipe_id}/favorite/",
                headers=user_b.headers,
            )
            assert r_fav.status_code == 201
            r_cart = self.api(
                "POST",
                f"/api/recipes/{recipe_id}/shopping_cart/",
                headers=user_b.headers,
            )
            assert r_cart.status_code == 201

        add_relations()

        @self.step("Скачивание списка покупок")
        def download_shopping():
            r = self.api(
                "GET",
                "/api/recipes/download_shopping_cart/",
                headers=user_b.headers,
            )
            assert r.status_code == 200
            assert "text/plain" in r.headers.get("Content-Type", "")
            assert self.ingredients[0]["name"] in r.text

        download_shopping()

        @self.step("Подписка пользователя B на пользователя A")
        def subscribe():
            r = self.api(
                "POST",
                f"/api/users/{user_a.id}/subscribe/",
                headers=user_b.headers,
            )
            assert r.status_code == 201

        subscribe()

        @self.step("Удаление рецепта автором")
        def delete_recipe():
            r = self.api(
                "DELETE",
                f"/api/recipes/{recipe_id}/",
                headers=user_a.headers,
            )
            assert r.status_code == 204

        delete_recipe()

        @self.step("Удаление аватара")
        def delete_avatar():
            r = self.api(
                "DELETE",
                "/api/users/me/avatar/",
                headers=user_a.headers,
            )
            assert r.status_code == 204

        delete_avatar()

        print(
            f"\n📊 Итого: ✅ {self.passed} пройдено, "
            f"❌ {self.failed} упало\n"
        )
        if self.errors:
            print("Ошибки:")
            for name, msg in self.errors:
                print(f"  • {name}: {msg}")
        return self.failed == 0


if __name__ == "__main__":
    success = SmokeTest().run()
    sys.exit(0 if success else 1)
