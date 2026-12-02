"""Валидация при создании рецепта: все ошибки должны давать 400, а не 500."""
import pytest

from recipes.models import Recipe

pytestmark = pytest.mark.django_db

RECIPES_URL = '/api/recipes/'

CASES = [
    pytest.param(lambda p, i, t: p.update(ingredients=[]),
                 id='empty-ingredients'),
    pytest.param(lambda p, i, t: p.pop('ingredients'),
                 id='no-ingredients-key'),
    pytest.param(lambda p, i, t: p.update(
        ingredients=[{'id': 999999, 'amount': 1}]), id='unknown-ingredient'),
    pytest.param(lambda p, i, t: p.update(ingredients=[{'id': i.id}]),
                 id='ingredient-without-amount'),
    pytest.param(lambda p, i, t: p.update(ingredients=[{'amount': 1}]),
                 id='ingredient-without-id'),
    pytest.param(lambda p, i, t: p.update(
        ingredients=[{'id': i.id, 'amount': 0}]), id='zero-amount'),
    pytest.param(lambda p, i, t: p.update(
        ingredients=[{'id': i.id, 'amount': -5}]), id='negative-amount'),
    pytest.param(lambda p, i, t: p.update(
        ingredients=[{'id': i.id, 'amount': 'abc'}]), id='non-numeric-amount'),
    pytest.param(lambda p, i, t: p.update(ingredients=[
        {'id': i.id, 'amount': 1}, {'id': i.id, 'amount': 2}]),
        id='duplicate-ingredients'),
    pytest.param(lambda p, i, t: p.update(tags=[]), id='empty-tags'),
    pytest.param(lambda p, i, t: p.pop('tags'), id='no-tags-key'),
    pytest.param(lambda p, i, t: p.update(tags=[999999]), id='unknown-tag'),
    pytest.param(lambda p, i, t: p.update(tags=[t.id, t.id]),
                 id='duplicate-tags'),
    pytest.param(lambda p, i, t: p.pop('name'), id='no-name'),
    pytest.param(lambda p, i, t: p.update(name=''), id='empty-name'),
    pytest.param(lambda p, i, t: p.pop('text'), id='no-text'),
    pytest.param(lambda p, i, t: p.pop('image'), id='no-image'),
    pytest.param(lambda p, i, t: p.pop('cooking_time'),
                 id='no-cooking-time'),
    pytest.param(lambda p, i, t: p.update(cooking_time=-1),
                 id='negative-cooking-time'),
    pytest.param(lambda p, i, t: p.update(cooking_time='abc'),
                 id='non-numeric-cooking-time'),
]


@pytest.mark.parametrize('mutate', CASES)
def test_invalid_payload_returns_400(user_client, recipe_payload,
                                     ingredient, tag, mutate):
    mutate(recipe_payload, ingredient, tag)
    response = user_client.post(RECIPES_URL, recipe_payload, format='json')
    assert response.status_code == 400, response.data
    assert Recipe.objects.count() == 0


def test_invalid_payload_on_update(author_client, recipe,
                                   recipe_payload, ingredient, tag):
    recipe_payload['ingredients'] = [{'id': 999999, 'amount': 1}]
    response = author_client.put(
        f'{RECIPES_URL}{recipe.id}/', recipe_payload, format='json')
    assert response.status_code == 400
    assert recipe.recipe_ingredients.count() == 1
