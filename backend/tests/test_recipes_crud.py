"""CRUD рецептов, контракт ответа и права доступа."""
import json
import pytest

from recipes.models import Recipe

from .conftest import (PAGINATION_FIELDS, RECIPE_FIELDS, USER_FIELDS)

pytestmark = pytest.mark.django_db

RECIPES_URL = '/api/recipes/'


def detail_url(recipe_id):
    return f'{RECIPES_URL}{recipe_id}/'


class TestRead:
    def test_list_anonymous(self, anon_client, recipe):
        response = anon_client.get(RECIPES_URL)
        assert response.status_code == 200
        assert PAGINATION_FIELDS <= set(response.data)

    def test_detail_contract(self, anon_client, recipe):
        response = anon_client.get(detail_url(recipe.id))
        assert response.status_code == 200
        assert set(response.data) == RECIPE_FIELDS
        assert 'pub_date' not in response.data
        assert set(response.data['author']) == USER_FIELDS
        assert set(response.data['tags'][0]) == {'id', 'name', 'slug'}
        assert set(response.data['ingredients'][0]) == {
            'id', 'name', 'measurement_unit', 'amount'}

    def test_amount_is_number(self, anon_client, recipe):
        """В JSON, который уходит клиенту, amount — число, а не строка."""
        response = anon_client.get(detail_url(recipe.id))
        payload = json.loads(response.content)
        amount = payload['ingredients'][0]['amount']
        assert (isinstance(amount, (int, float))
                and not isinstance(amount, bool))

    def test_flags_false_for_anonymous(self, anon_client, recipe):
        data = anon_client.get(detail_url(recipe.id)).data
        assert not data['is_favorited']
        assert not data['is_in_shopping_cart']

    def test_detail_missing(self, anon_client):
        assert anon_client.get(detail_url(999999)).status_code == 404


class TestCreate:
    def test_create_returns_full_object(self, user_client, user,
                                        recipe_payload, ingredient, tag):
        response = user_client.post(RECIPES_URL, recipe_payload, format='json')
        print(response.data)  # ← временная строка
        assert response.status_code == 201
        assert set(response.data) == RECIPE_FIELDS
        assert response.data['author']['id'] == user.id
        assert response.data['name'] == recipe_payload['name']
        assert [t['id'] for t in response.data['tags']] == [tag.id]
        assert response.data['ingredients'][0]['id'] == ingredient.id
        assert not response.data['is_favorited']

        created = Recipe.objects.get(pk=response.data['id'])
        assert created.author == user
        assert created.recipe_ingredients.count() == 1

    def test_create_anonymous(self, anon_client, recipe_payload):
        assert anon_client.post(
            RECIPES_URL, recipe_payload, format='json').status_code == 401
        assert Recipe.objects.count() == 0


class TestUpdate:
    def test_author_can_update(self, author_client, recipe, second_tag,
                               second_ingredient, recipe_payload):
        payload = {**recipe_payload,
                   'name': 'Обновлённый рецепт',
                   'tags': [second_tag.id],
                   'ingredients': [{'id': second_ingredient.id,
                                    'amount': 250}]}
        response = author_client.put(detail_url(recipe.id),
                                     payload, format='json')
        assert response.status_code == 200
        assert set(response.data) == RECIPE_FIELDS
        assert response.data['name'] == 'Обновлённый рецепт'
        recipe.refresh_from_db()
        assert recipe.name == 'Обновлённый рецепт'
        assert [t.id for t in recipe.tags.all()] == [second_tag.id]
        assert recipe.recipe_ingredients.count() == 1
        assert recipe.recipe_ingredients.first(
        ).ingredient == second_ingredient

    def test_patch_with_full_payload(self, author_client, recipe,
                                     recipe_payload):
        recipe_payload['name'] = 'Обновлено через PATCH'
        response = author_client.patch(
            detail_url(recipe.id), recipe_payload, format='json')
        assert response.status_code == 200
        assert set(response.data) == RECIPE_FIELDS
        assert response.data['name'] == 'Обновлено через PATCH'
        recipe.refresh_from_db()
        assert recipe.name == 'Обновлено через PATCH'

    @pytest.mark.parametrize('field', ['tags', 'ingredients'])
    def test_patch_requires_field(self, author_client, recipe,
                                  recipe_payload, field):
        """Контракт коллекции: tags и ingredients обязательны и при PATCH."""
        recipe_payload.pop(field)
        response = author_client.patch(
            detail_url(recipe.id), recipe_payload, format='json')
        assert response.status_code == 400
        assert field in response.data

    def test_stranger_forbidden(self, stranger_client, recipe, recipe_payload):
        response = stranger_client.put(
            detail_url(recipe.id), recipe_payload, format='json')
        assert response.status_code == 403
        recipe.refresh_from_db()
        assert recipe.name != recipe_payload['name']

    # def test_staff_can_update(self, staff_client, recipe, recipe_payload):
    #     response = staff_client.put(
    #         detail_url(recipe.id), recipe_payload, format='json')
    #     assert response.status_code == 200

    def test_staff_cannot_update(self, staff_client, recipe,
                                recipe_payload):
        response = staff_client.put(
            detail_url(recipe.id), recipe_payload, format='json'
        )
        assert response.status_code == 403
        recipe.refresh_from_db()
        assert recipe.name != recipe_payload['name']

    def test_anonymous(self, anon_client, recipe, recipe_payload):
        assert anon_client.put(
            detail_url(recipe.id), recipe_payload, format='json'
        ).status_code == 401


class TestDelete:
    def test_author_can_delete(self, author_client, recipe):
        assert author_client.delete(detail_url(recipe.id)).status_code == 204
        assert not Recipe.objects.filter(pk=recipe.id).exists()

    def test_stranger_forbidden(self, stranger_client, recipe):
        assert stranger_client.delete(detail_url(recipe.id)).status_code == 403
        assert Recipe.objects.filter(pk=recipe.id).exists()

    # def test_staff_can_delete(self, staff_client, recipe):
    #     assert staff_client.delete(detail_url(recipe.id)).status_code == 204
    #     assert not Recipe.objects.filter(pk=recipe.id).exists()

    def test_staff_cannot_delete(self, staff_client, recipe):
        assert staff_client.delete(
            detail_url(recipe.id)
        ).status_code == 403
        assert Recipe.objects.filter(pk=recipe.id).exists()

    def test_anonymous(self, anon_client, recipe):
        assert anon_client.delete(detail_url(recipe.id)).status_code == 401
        assert Recipe.objects.filter(pk=recipe.id).exists()

    def test_missing_recipe(self, author_client):
        assert author_client.delete(detail_url(999999)).status_code == 404
