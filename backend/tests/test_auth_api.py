"""Регистрация, токены, текущий пользователь, смена пароля."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token

from .conftest import NEW_PASSWORD, PASSWORD

User = get_user_model()
pytestmark = pytest.mark.django_db

USERS_URL = '/api/users/'
LOGIN_URL = '/api/auth/token/login/'
LOGOUT_URL = '/api/auth/token/logout/'
ME_URL = '/api/users/me/'
SET_PASSWORD_URL = '/api/users/set_password/'


@pytest.fixture
def registration_payload():
    return {
        'email': 'new@example.com', 'username': 'new-user',
        'first_name': 'Новый', 'last_name': 'Пользователь',
        'password': PASSWORD,
    }


class TestRegistration:
    def test_success(self, anon_client, registration_payload):
        response = anon_client.post(
            USERS_URL, registration_payload, format='json')
        assert response.status_code == 201
        assert 'password' not in response.data
        assert ({'id', 'email', 'username', 'first_name', 'last_name'}
                <= set(response.data))
        created = User.objects.get(email=registration_payload['email'])
        assert created.username == registration_payload['username']
        assert created.check_password(PASSWORD)
        assert not created.is_staff and not created.is_superuser

    @pytest.mark.parametrize('field', ['email', 'username'])
    def test_duplicate(self, anon_client, user, registration_payload, field):
        registration_payload[field] = getattr(user, field)
        response = anon_client.post(
            USERS_URL, registration_payload, format='json')
        assert response.status_code == 400
        assert field in response.data

    @pytest.mark.parametrize('field', [
        'email', 'username', 'first_name', 'last_name', 'password'])
    def test_missing_field(self, anon_client, registration_payload, field):
        registration_payload.pop(field)
        response = anon_client.post(
            USERS_URL, registration_payload, format='json')
        assert response.status_code == 400

    @pytest.mark.parametrize('password', ['123', '12345678', 'password'])
    def test_weak_password(self, anon_client, registration_payload, password):
        registration_payload['password'] = password
        response = anon_client.post(
            USERS_URL, registration_payload, format='json')
        assert response.status_code == 400
        assert User.objects.count() == 0

    @pytest.mark.parametrize('field,value', [
        ('email', 'not-an-email'),
        ('username', 'bad user!'),
    ])
    def test_invalid_format(self, anon_client, registration_payload,
                            field, value):
        registration_payload[field] = value
        response = anon_client.post(
            USERS_URL, registration_payload, format='json')
        assert response.status_code == 400


class TestToken:
    def test_login_success(self, anon_client, user):
        response = anon_client.post(
            LOGIN_URL,
            {'email': user.email, 'password': PASSWORD},
            format='json'
        )
        assert response.status_code == 200
        assert 'auth_token' in response.data
        assert Token.objects.filter(
            user=user, key=response.data['auth_token']).exists()

    @pytest.mark.parametrize('credentials', [
        {'email': 'user@example.com', 'password': 'wrong'},
        {'email': 'ghost@example.com', 'password': PASSWORD},
        {'email': 'user', 'password': PASSWORD},
    ], ids=['wrong-password', 'unknown-email', 'username-instead-of-email'])
    def test_login_failure(self, anon_client, user, credentials):
        response = anon_client.post(LOGIN_URL, credentials, format='json')
        assert response.status_code == 400

    def test_token_grants_access(self, anon_client, user):
        token = anon_client.post(
            LOGIN_URL, {'email': user.email, 'password': PASSWORD},
            format='json').data['auth_token']
        anon_client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        response = anon_client.get(ME_URL)
        assert response.status_code == 200
        assert response.data['email'] == user.email

    def test_logout_deletes_token(self, user_client, user):
        assert Token.objects.filter(user=user).exists()
        response = user_client.post(LOGOUT_URL)
        assert response.status_code == 204
        assert not Token.objects.filter(user=user).exists()

    def test_logout_anonymous(self, anon_client):
        assert anon_client.post(LOGOUT_URL).status_code == 401

    def test_invalid_token(self, anon_client):
        anon_client.credentials(HTTP_AUTHORIZATION='Token invalid-key')
        assert anon_client.get(ME_URL).status_code == 401


class TestCurrentUser:
    def test_me_anonymous(self, anon_client):
        assert anon_client.get(ME_URL).status_code == 401

    def test_me_returns_own_data(self, user_client, user):
        response = user_client.get(ME_URL)
        assert response.status_code == 200
        assert response.data['id'] == user.id
        assert response.data['email'] == user.email

    def test_set_password(self, user_client, anon_client, user):
        response = user_client.post(
            SET_PASSWORD_URL,
            {'current_password': PASSWORD, 'new_password': NEW_PASSWORD},
            format='json')
        assert response.status_code == 204
        user.refresh_from_db()
        assert user.check_password(NEW_PASSWORD)
        assert anon_client.post(
            LOGIN_URL, {'email': user.email, 'password': NEW_PASSWORD},
            format='json').status_code == 200

    def test_set_password_wrong_current(self, user_client):
        response = user_client.post(
            SET_PASSWORD_URL,
            {'current_password': 'wrong', 'new_password': NEW_PASSWORD},
            format='json')
        assert response.status_code == 400

    def test_set_password_anonymous(self, anon_client):
        response = anon_client.post(
            SET_PASSWORD_URL,
            {'current_password': PASSWORD, 'new_password': NEW_PASSWORD},
            format='json')
        assert response.status_code == 401
