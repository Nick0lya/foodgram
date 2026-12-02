"""Маршруты API приложения users.

Регистрирует роутер для пользователей и подключает URL'ы
djoser для работы с токенами аутентификации.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CustomUserViewSet

router = DefaultRouter()
router.register('users', CustomUserViewSet, basename='users')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('djoser.urls.authtoken')),
]
