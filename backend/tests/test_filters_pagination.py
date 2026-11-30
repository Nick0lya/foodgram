"""Фильтрация рецептов (теги — логика ИЛИ), поиск ингредиентов, пагинация."""
import pytest
from django.conf import settings

from recipes.models import Favorite, Ingredient, ShoppingList
from recipes.pagination import CustomPagination

pytestmark = pytest.mark.django_db

RECIPES_URL = '/api/recipes/'
PAGE_SIZE = getattr(CustomPagination, 'page_size', None) or \
    settings.REST_FRAMEWORK['PAGE_SIZE']


class TestTagsFilter:
    def test_multiple_tags_use_or_logic(self, anon_client, make_recipe, author,
                                        tag, second_tag, third_tag):
        first = make_recipe(author, name='A', tags=[tag])
        second = make_recipe(author, name='B', tags=[second_tag])
        both = make_recipe(author, name='AB', tags=[tag, second_tag])
        make_recipe(author, name='C', tags=[third_tag])

        response = anon_client.get(
            RECIPES_URL, {'tags': [tag.slug, second_tag.slug]})
        assert response.status_code == 200
        ids = {item['id'] for item in response.data['results']}
        assert ids == {first.id, second.id, both.id}

    def test_no_duplicates(self, anon_client, make_recipe, author, tag, second_tag):
        make_recipe(author, tags=[tag, second_tag])
        response = anon_client.get(
            RECIPES_URL, {'tags': [tag.slug, second_tag.slug]})
        results = response.data['results']
        assert len(results) == len({item['id'] for item in results}) == 1

    def test_single_tag(self, anon_client, make_recipe, author, tag, second_tag):
        expected = make_recipe(author, tags=[tag])
        make_recipe(author, tags=[second_tag])
        response = anon_client.get(RECIPES_URL, {'tags': tag.slug})
        assert [item['id'] for item in response.data['results']] == [expected.id]

    # def test_unknown_tag_returns_empty(self, anon_client, recipe):
    #     response = anon_client.get(RECIPES_URL, {'tags': 'no-such-tag'})
    #     assert response.data['count'] == 0

    def test_unknown_tag_slug_rejected(self, anon_client, recipe):
        """Несуществующий slug не проходит валидацию фильтра → 400."""
        response = anon_client.get(RECIPES_URL, {'tags': 'no-such-tag'})
        assert response.status_code == 400, response.data
        assert 'tags' in response.data

class TestOtherFilters:
    def test_author_filter(self, anon_client, make_recipe, author, stranger):
        expected = make_recipe(author, name='Авторский')
        make_recipe(stranger, name='Чужой')
        response = anon_client.get(RECIPES_URL, {'author': author.id})
        assert [item['id'] for item in response.data['results']] == [expected.id]

    def test_is_favorited(self, user_client, user, make_recipe, author):
        favorite = make_recipe(author, name='В избранном')
        make_recipe(author, name='Обычный')
        Favorite.objects.create(user=user, recipe=favorite)
        response = user_client.get(RECIPES_URL, {'is_favorited': 1})
        assert [item['id'] for item in response.data['results']] == [favorite.id]

    def test_is_in_shopping_cart(self, user_client, user, make_recipe, author):
        in_cart = make_recipe(author, name='В корзине')
        make_recipe(author, name='Обычный')
        ShoppingList.objects.create(user=user, recipe=in_cart)
        response = user_client.get(RECIPES_URL, {'is_in_shopping_cart': 1})
        assert [item['id'] for item in response.data['results']] == [in_cart.id]

    def test_combined_filters(self, anon_client, make_recipe, author, stranger,
                              tag, second_tag):
        expected = make_recipe(author, name='Совпадение', tags=[tag])
        make_recipe(author, name='Другой тег', tags=[second_tag])
        make_recipe(stranger, name='Другой автор', tags=[tag])
        response = anon_client.get(
            RECIPES_URL, {'tags': tag.slug, 'author': author.id})
        assert [item['id'] for item in response.data['results']] == [expected.id]


# class TestIngredientSearch:
#     def test_prefix_search_case_insensitive(self, anon_client, db):
#         from recipes.models import Ingredient
#         Ingredient.objects.create(name='Молоко', measurement_unit='мл')
#         Ingredient.objects.create(name='Молоко сгущённое', measurement_unit='г')
#         Ingredient.objects.create(name='Картофель', measurement_unit='г')

#         response = anon_client.get('/api/ingredients/', {'name': 'мол'})
#         assert response.status_code == 200
#         names = {item['name'] for item in response.data}
#         assert names == {'Молоко', 'Молоко сгущённое'}

#     def test_search_is_prefix_not_contains(self, anon_client, db):
#         from recipes.models import Ingredient
#         Ingredient.objects.create(name='Сгущённое молоко', measurement_unit='г')
#         response = anon_client.get('/api/ingredients/', {'name': 'молоко'})
#         assert response.data == []

class TestIngredientSearch:
    # def test_prefix_search_case_insensitive(self, anon_client, db):
    #     """Регистронезависимость проверяем на ASCII: SQLite LIKE работает только с ASCII."""
    #     Ingredient.objects.create(name='Milk', measurement_unit='ml')
    #     Ingredient.objects.create(name='Milk condensed', measurement_unit='g')
    #     Ingredient.objects.create(name='Potato', measurement_unit='g')

    #     response = anon_client.get('/api/ingredients/', {'name': 'mil'})
    #     assert response.status_code == 200
    #     assert {item['name'] for item in response.data} == {
    #         'Milk', 'Milk condensed'}

    def test_prefix_search(self, anon_client, db):
        Ingredient.objects.create(name='Milk', measurement_unit='ml')
        Ingredient.objects.create(name='Milk condensed', measurement_unit='g')
        Ingredient.objects.create(name='Potato', measurement_unit='g')

        response = anon_client.get('/api/ingredients/', {'name': 'Mil'})
        assert response.status_code == 200
        assert {item['name'] for item in response.data} == {
            'Milk', 'Milk condensed'}

    def test_search_is_case_sensitive(self, anon_client, db):
        """Контракт коллекции: регистр учитывается."""
        Ingredient.objects.create(name='Молоко', measurement_unit='мл')
        response = anon_client.get('/api/ingredients/', {'name': 'молоко'})
        assert response.data == []

    def test_prefix_search_cyrillic(self, anon_client, db):
        """Кириллица: проверяем сам факт поиска по префиксу."""
        Ingredient.objects.create(name='Молоко', measurement_unit='мл')
        Ingredient.objects.create(name='Молоко сгущённое', measurement_unit='г')
        Ingredient.objects.create(name='Картофель', measurement_unit='г')

        response = anon_client.get('/api/ingredients/', {'name': 'Мол'})
        assert {item['name'] for item in response.data} == {
            'Молоко', 'Молоко сгущённое'}

    def test_search_is_prefix_not_contains(self, anon_client, db):
        """Поиск только с начала строки, а не по вхождению."""
        Ingredient.objects.create(name='Сгущённое молоко', measurement_unit='г')
        response = anon_client.get('/api/ingredients/', {'name': 'молоко'})
        assert response.data == []

class TestPagination:
    def test_page_size_and_count(self, anon_client, make_recipe, author):
        total = PAGE_SIZE + 3
        for index in range(total):
            make_recipe(author, name=f'Рецепт {index}')
        response = anon_client.get(RECIPES_URL)
        assert response.data['count'] == total
        assert len(response.data['results']) == PAGE_SIZE
        assert response.data['next'] is not None
        assert response.data['previous'] is None

    def test_second_page_has_other_ids(self, anon_client, make_recipe, author):
        for index in range(PAGE_SIZE + 3):
            make_recipe(author, name=f'Рецепт {index}')
        first = anon_client.get(RECIPES_URL).data['results']
        second = anon_client.get(RECIPES_URL, {'page': 2}).data['results']
        assert not {i['id'] for i in first} & {i['id'] for i in second}

    def test_invalid_page(self, anon_client, recipe):
        assert anon_client.get(RECIPES_URL, {'page': 999}).status_code == 404

    @pytest.mark.skipif(
        not getattr(CustomPagination, 'page_size_query_param', None),
        reason='Пагинатор не поддерживает изменение размера страницы')
    def test_limit_param(self, anon_client, make_recipe, author):
        for index in range(5):
            make_recipe(author, name=f'Рецепт {index}')
        param = CustomPagination.page_size_query_param
        response = anon_client.get(RECIPES_URL, {param: 2})
        assert len(response.data['results']) == 2
        assert response.data['count'] == 5
