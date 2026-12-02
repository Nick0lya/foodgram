"""Настройки админ-панели Django для приложения recipes.

Регистрирует модели Tag, Ingredient, Recipe, Favorite, ShoppingList, Follow
и настраивает отображение списков, поиск и inline-формы для ингредиентов.
"""

from django.contrib import admin
from django.db.models import Count

from .models import (
    Favorite,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingList,
    Tag,
)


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
            favorites_count_annotated=Count('favorites')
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


@admin.register(ShoppingList)
class ShoppingListAdmin(admin.ModelAdmin):
    """Админка для модели ShoppingList."""

    list_display = ('user', 'recipe')
