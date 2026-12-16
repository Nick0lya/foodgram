"""Избранное и список покупок, выгрузка списка покупок."""
import pytest

# from recipes.models import Favorite, ShoppingList
from recipes.models import Favorite, Purchase

from .conftest import SHORT_RECIPE_FIELDS

pytestmark = pytest.mark.django_db


@pytest.fixture(params=['favorite', 'shopping_cart'])
def relation(request):
    return request.param


def relation_url(recipe_id, relation):
    return f'/api/recipes/{recipe_id}/{relation}/'


class TestRelations:
    def test_add_returns_short_recipe(self, user_client, recipe, relation):
        response = user_client.post(relation_url(recipe.id, relation))
        assert response.status_code == 201
        assert set(response.data) == SHORT_RECIPE_FIELDS
        assert response.data['id'] == recipe.id

    def test_add_twice(self, user_client, recipe, relation):
        user_client.post(relation_url(recipe.id, relation))
        assert user_client.post(
            relation_url(recipe.id, relation)).status_code == 400

    def test_remove(self, user_client, user, recipe, relation):
        user_client.post(relation_url(recipe.id, relation))
        assert user_client.delete(
            relation_url(recipe.id, relation)).status_code == 204
        # model = Favorite if relation == 'favorite' else ShoppingList
        model = Favorite if relation == 'favorite' else Purchase
        assert not model.objects.filter(user=user, recipe=recipe).exists()

    def test_remove_missing(self, user_client, recipe, relation):
        # assert user_client.delete(
        #     relation_url(recipe.id, relation)).status_code == 400
        assert user_client.delete(
            relation_url(recipe.id, relation)).status_code == 404

    def test_anonymous(self, anon_client, recipe, relation):
        url = relation_url(recipe.id, relation)
        assert anon_client.post(url).status_code == 401
        assert anon_client.delete(url).status_code == 401

    def test_missing_recipe(self, user_client, relation):
        assert user_client.post(
            relation_url(999999, relation)).status_code == 404

    def test_isolated_between_users(self, user_client, stranger_client,
                                    recipe, relation):
        user_client.post(relation_url(recipe.id, relation))
        flag = ('is_favorited'
                if relation == 'favorite'
                else 'is_in_shopping_cart')
        assert user_client.get(
            f'/api/recipes/{recipe.id}/'
        ).data[flag]
        assert not stranger_client.get(
            f'/api/recipes/{recipe.id}/'
        ).data[flag]


class TestDownloadShoppingCart:
    URL = '/api/recipes/download_shopping_cart/'

    def test_aggregates_ingredients(
            self, user_client, user, author, make_recipe, ingredient,
            second_ingredient):
        first = make_recipe(author, name='Первый',
                            amounts={ingredient: 100,
                                     second_ingredient: 50
                                     })
        second = make_recipe(author, name='Второй',
                             amounts={ingredient: 200})
        for recipe in (first, second):
            user_client.post(f'/api/recipes/{recipe.id}/shopping_cart/')

        response = user_client.get(self.URL)
        assert response.status_code == 200
        assert response['Content-Type'].startswith('text/plain')
        assert 'attachment' in response['Content-Disposition']
        content = b''.join(response.streaming_content).decode('utf-8')
        assert ingredient.name in content
        assert '300' in content          # 100 + 200 по одному ингредиенту
        assert second_ingredient.name in content

    def test_empty_cart(self, user_client):
        response = user_client.get(self.URL)
        assert response.status_code == 200
        content = b''.join(
            response.streaming_content).decode('utf-8')
        assert 'Список покупок' in content

    def test_anonymous(self, anon_client):
        assert anon_client.get(self.URL).status_code == 401
