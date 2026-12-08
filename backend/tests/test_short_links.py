"""Тесты коротких ссылок на рецепты."""
import pytest


pytestmark = pytest.mark.django_db


class TestShortLinks:
    """Проверка коротких ссылок рецептов."""

    def test_get_link_endpoint(self, anon_client, recipe):
        url = f'/api/recipes/{recipe.id}/get-link/'
        response = anon_client.get(url)

        assert response.status_code == 200
        assert set(response.data) == {'short-link'}
        assert response.data['short-link'].endswith(f'/s/{recipe.id}/')

    def test_short_link_redirect(self, anon_client, recipe):
        response = anon_client.get(f'/s/{recipe.id}/')

        assert response.status_code == 302
        assert response['Location'] == f'/recipes/{recipe.id}/'

    def test_short_link_missing_recipe(self, anon_client):
        response = anon_client.get('/s/999999/')

        assert response.status_code == 404
