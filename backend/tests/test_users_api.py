"""Список пользователей, профиль, аватар."""
import pytest

# from users.models import Follow
from recipes.models import Follow

from .conftest import IMAGE_DATA_URI, PAGINATION_FIELDS, USER_FIELDS

pytestmark = pytest.mark.django_db

AVATAR_URL = '/api/users/me/avatar/'


class TestUsersList:
    def test_list_available_for_anonymous(self, anon_client, user):
        response = anon_client.get('/api/users/')
        assert response.status_code == 200
        assert PAGINATION_FIELDS <= set(response.data)

    def test_retrieve_fields(self, anon_client, user):
        response = anon_client.get(f'/api/users/{user.id}/')
        assert response.status_code == 200
        assert set(response.data) == USER_FIELDS

    def test_retrieve_missing(self, anon_client):
        assert anon_client.get('/api/users/999999/').status_code == 404

    def test_is_subscribed_false_for_anonymous(self, anon_client, author):
        assert not anon_client.get(
            f'/api/users/{author.id}/').data['is_subscribed']

    def test_is_subscribed_reflects_follow(self, user_client, user, author):
        assert not user_client.get(
            f'/api/users/{author.id}/').data['is_subscribed']
        Follow.objects.create(user=user, author=author)
        assert user_client.get(
            f'/api/users/{author.id}/').data['is_subscribed']


class TestAvatar:
    def test_upload_and_delete(self, user_client, user):
        response = user_client.put(
            AVATAR_URL, {'avatar': IMAGE_DATA_URI}, format='json')
        assert response.status_code == 200
        assert set(response.data) == {'avatar'}
        assert response.data['avatar'].endswith('.png')

        user.refresh_from_db()
        assert user.avatar
        assert user_client.get('/api/users/me/').data['avatar'] is not None

        assert user_client.delete(AVATAR_URL).status_code == 204
        user.refresh_from_db()
        assert not user.avatar
        assert user_client.get('/api/users/me/').data['avatar'] is None

    def test_upload_replaces_previous(self, user_client, user):
        user_client.put(AVATAR_URL, {'avatar': IMAGE_DATA_URI}, format='json')
        user.refresh_from_db()
        first_name = user.avatar.name
        user_client.put(AVATAR_URL, {'avatar': IMAGE_DATA_URI}, format='json')
        user.refresh_from_db()
        assert user.avatar.name != first_name

    @pytest.mark.parametrize('value', [
        'not-an-image',
        'data:image/png;base64,%%%%invalid%%%%',
    ], ids=['plain-text', 'broken-base64'])
    def test_invalid_image(self, user_client, value):
        response = user_client.put(
            AVATAR_URL, {'avatar': value}, format='json')
        assert response.status_code == 400

    def test_missing_field(self, user_client):
        assert user_client.put(
            AVATAR_URL, {}, format='json').status_code == 400

    def test_anonymous(self, anon_client):
        assert anon_client.put(
            AVATAR_URL, {'avatar': IMAGE_DATA_URI}, format='json'
        ).status_code == 401

    def test_method_not_allowed(self, user_client):
        assert user_client.post(
            AVATAR_URL, {}, format='json').status_code == 405
