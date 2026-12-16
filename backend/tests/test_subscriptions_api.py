"""Подписки, отписки, список подписок, recipes_limit."""
import pytest

from recipes.models import Follow

from .conftest import (PAGINATION_FIELDS, SHORT_RECIPE_FIELDS,
                       SUBSCRIBE_FIELDS)

pytestmark = pytest.mark.django_db

SUBSCRIPTIONS_URL = '/api/users/subscriptions/'


def subscribe_url(user_id):
    return f'/api/users/{user_id}/subscribe/'


class TestSubscribe:
    def test_subscribe_success(self, user_client, user, author):
        response = user_client.post(subscribe_url(author.id))
        assert response.status_code == 201
        assert set(response.data) == SUBSCRIBE_FIELDS
        assert response.data['id'] == author.id
        assert response.data['is_subscribed'] is True
        assert Follow.objects.filter(user=user, author=author).exists()

    def test_subscribe_to_self(self, user_client, user):
        response = user_client.post(subscribe_url(user.id))
        assert response.status_code == 400
        assert not Follow.objects.filter(user=user, author=user).exists()

    def test_subscribe_twice(self, user_client, author):
        user_client.post(subscribe_url(author.id))
        assert user_client.post(subscribe_url(author.id)).status_code == 400
        assert Follow.objects.count() == 1

    def test_subscribe_missing_author(self, user_client):
        assert user_client.post(subscribe_url(999999)).status_code == 404

    def test_subscribe_anonymous(self, anon_client, author):
        assert anon_client.post(subscribe_url(author.id)).status_code == 401

    def test_unsubscribe_success(self, user_client, user, author):
        Follow.objects.create(user=user, author=author)
        assert user_client.delete(subscribe_url(author.id)).status_code == 204
        assert not Follow.objects.filter(user=user, author=author).exists()

    def test_unsubscribe_not_subscribed(self, user_client, author):
        response = user_client.delete(subscribe_url(author.id))
        # assert response.status_code == 400
        assert response.status_code == 404

    def test_unsubscribe_anonymous(self, anon_client, author):
        assert anon_client.delete(subscribe_url(author.id)).status_code == 401


class TestSubscriptionsList:
    def test_only_followed_authors(self, user_client, user, author, stranger):
        Follow.objects.create(user=user, author=author)
        response = user_client.get(SUBSCRIPTIONS_URL)
        assert response.status_code == 200
        assert PAGINATION_FIELDS <= set(response.data)
        ids = [item['id'] for item in response.data['results']]
        assert ids == [author.id]

    def test_recipes_and_count(self, user_client, user, author, make_recipe):
        make_recipe(author, name='Первый')
        make_recipe(author, name='Второй')
        Follow.objects.create(user=user, author=author)
        item = user_client.get(SUBSCRIPTIONS_URL).data['results'][0]
        assert item['recipes_count'] == 2
        assert len(item['recipes']) == 2
        assert set(item['recipes'][0]) == SHORT_RECIPE_FIELDS

    def test_recipes_limit(self, user_client, user, author, make_recipe):
        for index in range(5):
            make_recipe(author, name=f'Рецепт {index}')
        Follow.objects.create(user=user, author=author)
        item = user_client.get(
            SUBSCRIPTIONS_URL, {'recipes_limit': 2}).data['results'][0]
        assert len(item['recipes']) == 2
        assert item['recipes_count'] == 5

    def test_invalid_recipes_limit_ignored(self, user_client, user, author,
                                           make_recipe):
        make_recipe(author)
        Follow.objects.create(user=user, author=author)
        item = user_client.get(
            SUBSCRIPTIONS_URL, {'recipes_limit': 'abc'}).data['results'][0]
        assert len(item['recipes']) == 1

    def test_empty_subscriptions(self, user_client):
        response = user_client.get(SUBSCRIPTIONS_URL)
        assert response.status_code == 200
        assert response.data['count'] == 0

    def test_anonymous(self, anon_client):
        assert anon_client.get(SUBSCRIPTIONS_URL).status_code == 401
