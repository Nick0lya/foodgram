# flake8: noqa
"""Настройки для запуска pytest: изолированная БД, быстрые хешеры, отключённый HTTPS."""
from .settings import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = ['*']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Ускоряем создание пользователей в тестах
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# Фиксируем размер страницы, чтобы тесты пагинации были детерминированными
REST_FRAMEWORK = {**REST_FRAMEWORK, 'PAGE_SIZE': 6}  # noqa: F405

# Почта: новый формат Django 6 (MAILERS), письма копятся в mail.outbox
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.locmem.EmailBackend',
    },
}

# Тестовый клиент работает по HTTP — снимаем Secure-флаги
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
CSRF_TRUSTED_ORIGINS = ['http://testserver', 'http://localhost']