"""Разрешения (permissions) для API приложения recipes."""

from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAuthorOrReadOnly(BasePermission):
    """Изменение только для автора рецепта."""

    def has_permission(self, request, view):
        """Права на уровне списка объектов."""
        return request.method in SAFE_METHODS or request.user

    def has_object_permission(self, request, view, obj):
        """Права на уровне конкретного объекта."""
        return request.method in SAFE_METHODS or obj.author == request.user
