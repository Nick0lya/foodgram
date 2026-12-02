"""ASGI-конфигурация проекта Foodgram.

Экспонирует ASGI-callable как модульную переменную ``application``.
Подробнее: https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'foodgram_project.settings')

application = get_asgi_application()
