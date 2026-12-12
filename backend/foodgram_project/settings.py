"""Настройки проекта Foodgram.

Загружает переменные окружения из .env и настраивает
Django, DRF, djoser, БД, статику, медиа и безопасность.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

PAGINATE_SIZE = int(os.getenv('PAGINATE_SIZE', default=10))
load_dotenv(BASE_DIR / '.env')

# --- Базовые настройки -----------------------------------------------------
SECRET_KEY = os.getenv(
    'SECRET_KEY', default='Kuda_idem_my_s_pyatachkom?_Bolshoy-bolshoy_SECRET!'
)

# if not SECRET_KEY:
#     raise RuntimeError('Переменная окружения SECRET_KEY не задана')

DEBUG = os.getenv('DEBUG', default='False') == 'True'

# ALLOWED_HOSTS = [
#     host.strip()
#     for host in os.getenv(
#         'ALLOWED_HOSTS', 'localhost,127.0.0.1'
#     ).split(',')
#     if host.strip()
# ]

ALLOWED_HOSTS = (os.getenv('ALLOWED_HOSTS',
                           default='localhost,127.0.0.1').strip().split(','))

USE_X_FORWARDED_HOST = True

# --- Кастомная модель пользователя ----------------------------------------
AUTH_USER_MODEL = 'recipes.User'

# --- Подключённые приложения ----------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Сторонние приложения
    'rest_framework',
    'rest_framework.authtoken',
    'djoser',
    'django_filters',
    # Локальные приложения
    # 'users.apps.UsersConfig',
    'recipes.apps.RecipesConfig',
    'api.apps.ApiConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'foodgram_project.urls'

TEMPLATES = [
    {
        'BACKEND': (
            'django.template.backends.django.DjangoTemplates'
        ),
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'foodgram_project.wsgi.application'

# --- База данных -----------------------------------------------------------

if os.getenv('USE_SQLITE', default='False') == 'True':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('POSTGRES_DB', 'django'),
            'USER': os.getenv('POSTGRES_USER', 'django'),
            'PASSWORD': os.getenv('POSTGRES_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', 'db'),
            'PORT': os.getenv('DB_PORT', '5432'),
        }
    }

# --- Локализация -----------------------------------------------------------

LANGUAGE_CODE = 'ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

# --- Статика и медиа -------------------------------------------------------

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'static'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- CORS и DRF ------------------------------------------------------------

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.TokenAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_PAGINATION_CLASS': (
        'api.pagination.RecipePagination'
    ),
    'PAGE_SIZE': PAGINATE_SIZE,
}

# --- DJOSER ----------------------------------------------------------------

# DJOSER = {
#     'LOGIN_FIELD': 'email',
#     'USER_CREATE_PASSWORD_RETYPE': False,
#     'TOKEN_MODEL': 'rest_framework.authtoken.models.Token',
#     'SERIALIZERS': {
#         'user_create': (
#             'users.serializers.CustomUserCreateSerializer'
#         ),
#         'user': 'users.serializers.CustomUserSerializer',
#         'current_user': 'users.serializers.CustomUserSerializer',
#     },
# }

DJOSER = {
    'LOGIN_FIELD': 'email',
    'USER_CREATE_PASSWORD_RETYPE': False,
    'TOKEN_MODEL': 'rest_framework.authtoken.models.Token',
    'SERIALIZERS': {
        # 'user_create': ('api.serializers.CustomUserCreateSerializer'),
        'user_create': 'djoser.serializers.UserCreateSerializer',
        'user': 'api.serializers.UserWithSubscriptionSerializer',
        'current_user': ('api.serializers.UserWithSubscriptionSerializer'),
    },
    'PERMISSIONS': {
        'user': ['rest_framework.permissions.AllowAny',],
        'user_list': ['rest_framework.permissions.AllowAny',],
    },
}


# --- Валидация паролей -----------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': (
            'django.contrib.auth.password_validation'
            '.UserAttributeSimilarityValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation'
            '.MinimumLengthValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation'
            '.CommonPasswordValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation'
            '.NumericPasswordValidator'
        ),
    },
]

# --- E-mail ----------------------------------------------------------------

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}

# --- Настройки безопасности для HTTPS -------------------------------------

USE_HTTPS = os.getenv('USE_HTTPS', 'False') == 'True'

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = False  # Редирект делает Nginx, не Django
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    SESSION_COOKIE_SECURE = USE_HTTPS
    CSRF_COOKIE_SECURE = USE_HTTPS
    SECURE_HSTS_SECONDS = 31536000 if USE_HTTPS else 0
    SECURE_HSTS_INCLUDE_SUBDOMAINS = USE_HTTPS

# CSRF_TRUSTED_ORIGINS = [
#     origin.strip()
#     for origin in os.getenv(
#         'CSRF_TRUSTED_ORIGINS',
#         'http://localhost,http://127.0.0.1',
#     ).split(',')
#     if origin.strip()
# ]

CSRF_TRUSTED_ORIGINS = os.getenv(
    'CSRF_TRUSTED_ORIGINS',
    default='http://localhost,http://127.0.0.1'
).strip().split(',')

CSRF_TRUSTED_ORIGINS += [
    f'https://{host}' for host in ALLOWED_HOSTS
    if host not in ('localhost', '127.0.0.1')
]
