"""Разрешения (permissions) для API приложения recipes."""

from rest_framework import permissions

from rest_framework.permissions import (SAFE_METHODS, BasePermission,)


class IsAuthorOrReadOnly(BasePermission):
    """Изменение только для автора рецепта."""

    def has_permission(self, request, view):
        """Права на уровне списка объектов."""
        if request.method in SAFE_METHODS:
            return True
        return (
            request.user
            and request.user.is_authenticated
        )

    def has_object_permission(self, request, view, obj):
        """Права на уровне конкретного объекта."""
        if request.method in SAFE_METHODS:
            return True
        return obj.author == request.user


class UserPermission(permissions.BasePermission):
    """Разрешения для работы с пользователями.

    - Регистрация (create) - доступна всем
    - Просмотр списка и профиля (list, retrieve) - доступны всем
    - Остальные действия (update, destroy, me) - только аутентифицированным
    """

    def has_permission(self, request, view):
        """Проверяет права на уровне списка объектов."""
        # Регистрация доступна всем
        if view.action == 'create':
            return True

        # Просмотр списка и профиля доступен всем
        if view.action in ('list', 'retrieve'):
            return True

        # Остальные действия требуют аутентификации
        return request.user and request.user.is_authenticated
