"""Настройки админ-панели Django для приложения recipes.

Регистрирует модели Tag, Ingredient, Recipe, Favorite, ShoppingList, Follow
и настраивает отображение списков, поиск и inline-формы для ингредиентов.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count

from .models import (
    Favorite,
    Follow,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingList,
    Tag,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Настройка админки для модели пользователя."""

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'recipes_count',
        'followers_count',
        # 'is_staff',
        # 'date_joined',
    )
    search_fields = ('email', 'username')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    ordering = ('-date_joined',)
    # list_filter = ('email', 'username')
    # search_fields = ('email', 'username')

    def get_queryset(self, request):
        """Аннотация для подсчёта рецептов и подписчиков."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            recipes_count_annotated=Count(
                'recipes', distinct=True
            ),
            followers_count_annotated=Count(
                'following', distinct=True
            ),
        )

    @admin.display(
        description='Рецептов',
        ordering='recipes_count_annotated',
    )
    def recipes_count(self, obj):
        return obj.recipes_count_annotated

    @admin.display(
        description='Подписчиков',
        ordering='followers_count_annotated',
    )
    def followers_count(self, obj):
        return obj.followers_count_annotated


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    """Админка для модели Follow (подписки)."""

    list_display = ('user', 'author')
    search_fields = (
        'user__username',
        'author__username',
    )
    list_filter = ('author',)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Админка для модели Tag."""

    list_display = ('name', 'slug')
    search_fields = ('name',)


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    """Админка для модели Ingredient."""

    list_display = ('name', 'measurement_unit')
    search_fields = ('name',)
    list_filter = ('measurement_unit',)


class RecipeIngredientInline(admin.TabularInline):
    """Inline для ингредиентов рецепта в админке Recipe."""

    model = RecipeIngredient
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    """Админка для модели Recipe.

    Добавляет вычисляемое поле ``favorites_count`` — количество добавлений
    рецепта в избранное, по которому также доступна сортировка.
    """

    list_display = ('name', 'author', 'favorites_count', 'pub_date')
    search_fields = ('name', 'author__username')
    list_filter = ('tags',)
    inlines = (RecipeIngredientInline,)

    def get_queryset(self, request):
        """Аннотирует queryset количеством добавлений в избранное."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            favorites_count_annotated=Count('favorites', distinct=True)
        )

    @admin.display(
        description='В избранном',
        ordering='favorites_count_annotated',
    )
    def favorites_count(self, recipe):
        """Возвращает количество добавлений рецепта в избранное."""
        return recipe.favorites_count_annotated


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    """Админка для модели Favorite."""

    list_display = ('user', 'recipe')
    search_fields = (
        'user__username',
        'recipe__name',
    )


@admin.register(ShoppingList)
class ShoppingListAdmin(admin.ModelAdmin):
    """Админка для модели ShoppingList."""

    list_display = ('user', 'recipe')
    search_fields = (
        'user__username',
        'recipe__name',
    )
