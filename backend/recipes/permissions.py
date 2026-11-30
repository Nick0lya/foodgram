from rest_framework import permissions


class IsAuthorOrAdminOrReadOnly(permissions.BasePermission):
    """Разрешение: автор, администратор или только чтение."""

    def has_object_permission(self, request, view, user):
        # Разрешить чтение всем
        if request.method in permissions.SAFE_METHODS:
            return True

        # Разрешить изменение только автору или администратору
        return (user.author == request.user or request.user.is_staff)
