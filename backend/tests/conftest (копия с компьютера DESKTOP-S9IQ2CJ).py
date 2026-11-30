"""Общие фикстуры и константы контракта API."""
import base64
import struct
import zlib
from decimal import Decimal

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from recipes.models import Ingredient, Recipe, RecipeIngredient, Tag
from users.models import User

PASSWORD = 'Str0ngPass!2026'
NEW_PASSWORD = 'An0therPass!2026'

# Наборы полей из спецификации API
USER_FIELDS = {
    'email', 'id', 'username', 'first_name', 'last_name',
    'is_subscribed', 'avatar',
}
RECIPE_FIELDS = {
    'id', 'tags', 'author', 'ingredients', 'is_favorited',
    'is_in_shopping_cart', 'name', 'image', 'text', 'cooking_time',
}
SHORT_RECIPE_FIELDS = {'id', 'name', 'image', 'cooking_time'}
SUBSCRIBE_FIELDS = USER_FIELDS | {'recipes', 'recipes_count'}
PAGINATION_FIELDS = {'count', 'next', 'previous', 'results'}


def make_png(width=1, height=1, rgb=(255, 0, 0)):
    """Генерирует валидный PNG без внешних зависимостей."""
    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data
                + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    raw = b''.join(b'\x00' + bytes(rgb) * width for _ in range(height))
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(raw))
            + chunk(b'IEND', b''))


IMAGE_DATA_URI = 'data:image/png;base64,' + base64.b64encode(make_png()).decode()


@pytest.fixture(autouse=True)
def media_root(tmp_path, settings):
    """Каждый тест пишет загруженные файлы в свой временный каталог."""
    settings.MEDIA_ROOT = str(tmp_path / 'media')


@pytest.fixture
def client_factory():
    """Фабрика APIClient: у каждого пользователя свой экземпляр клиента."""
    def make(user=None):
        client = APIClient()
        if user is not None:
            token, _ = Token.objects.get_or_create(user=user)
            client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        return client
    return make


@pytest.fixture
def anon_client(client_factory):
    return client_factory()


def _create_user(email, username, first_name='Иван', last_name='Иванов'):
    return User.objects.create_user(
        email=email, username=username,
        first_name=first_name, last_name=last_name, password=PASSWORD,
    )


@pytest.fixture
def user(db):
    return _create_user('user@example.com', 'user')


@pytest.fixture
def author(db):
    return _create_user('author@example.com', 'author', 'Пётр', 'Петров')


@pytest.fixture
def stranger(db):
    """Пользователь, не являющийся автором рецептов."""
    return _create_user('stranger@example.com', 'stranger')


@pytest.fixture
def staff(db):
    admin = _create_user('admin@example.com', 'admin')
    admin.is_staff = True
    admin.save(update_fields=['is_staff'])
    return admin


@pytest.fixture
def user_client(client_factory, user):
    return client_factory(user)


@pytest.fixture
def author_client(client_factory, author):
    return client_factory(author)


@pytest.fixture
def stranger_client(client_factory, stranger):
    return client_factory(stranger)


@pytest.fixture
def staff_client(client_factory, staff):
    return client_factory(staff)


@pytest.fixture
def tag(db):
    return Tag.objects.create(name='Завтрак', slug='breakfast')


@pytest.fixture
def second_tag(db):
    return Tag.objects.create(name='Обед', slug='lunch')


@pytest.fixture
def third_tag(db):
    return Tag.objects.create(name='Ужин', slug='dinner')


@pytest.fixture
def ingredient(db):
    return Ingredient.objects.create(
        name='Картофель отварной', measurement_unit='г')


@pytest.fixture
def second_ingredient(db):
    return Ingredient.objects.create(name='Молоко', measurement_unit='мл')


@pytest.fixture
def recipe_payload(ingredient, tag):
    """Валидный payload для POST /api/recipes/."""
    return {
        'ingredients': [{'id': ingredient.id, 'amount': 100}],
        'tags': [tag.id],
        'image': IMAGE_DATA_URI,
        'name': 'Тестовый рецепт',
        'text': 'Приготовить по инструкции',
        'cooking_time': 30,
    }


@pytest.fixture
def make_recipe(db, ingredient):
    """Фабрика рецептов: make_recipe(author, name=..., tags=[...], amounts={...})."""
    def factory(author, name='Рецепт', tags=(), amounts=None, cooking_time=10):
        recipe = Recipe.objects.create(
            author=author, name=name, text='Описание',
            cooking_time=cooking_time, image='recipes/test.png',
        )
        if tags:
            recipe.tags.set(tags)
        for ing, amount in (amounts or {ingredient: Decimal('10.00')}).items():
            RecipeIngredient.objects.create(
                recipe=recipe, ingredient=ing, amount=amount)
        return recipe
    return factory


@pytest.fixture
def recipe(make_recipe, author, tag):
    return make_recipe(author, name='Авторский рецепт', tags=[tag])
