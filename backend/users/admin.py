"""Настройки админ-панели Django для приложения users.

Регистрирует кастомную модель User и настраивает отображение
списка пользователей, поиск и фильтры.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, Follow


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Настройка админки для модели пользователя."""

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'is_staff',
        'date_joined',
    )
    search_fields = ('email', 'username')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    ordering = ('-date_joined',)


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    """Админка для модели Follow."""

    list_display = ('user', 'author')
