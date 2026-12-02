"""WSGI-конфигурация проекта Foodgram.

Экспонирует WSGI-callable как модульную переменную ``application``.
Подробнее: https://docs.djangoproject.com/en/5.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'foodgram_project.settings')

application = get_wsgi_application()
