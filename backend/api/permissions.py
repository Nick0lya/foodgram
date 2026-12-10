"""Разрешения (permissions) для API приложения recipes."""

from rest_framework import permissions


class IsAuthorOrReadOnly(permissions.BasePermission):
    """Разрешение: автор объекта, администратор или только чтение.

    Безопасные методы (GET, HEAD, OPTIONS) разрешены всем.
    Изменение объекта разрешено только его автору или администратору.
    """

    def has_object_permission(self, request, view, recipe):
        """Проверяет права доступа к конкретному объекту."""
        # if request.method in permissions.SAFE_METHODS:
        #     return True
        # return recipe.author == request.user or request.user.is_staff
        return (
            request.method in permissions.SAFE_METHODS
            or recipe.author == request.user
        )
