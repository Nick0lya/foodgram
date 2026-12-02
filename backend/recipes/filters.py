"""Фильтры для моделей приложения recipes.

Содержит FilterSet для рецептов (по тегам, автору, избранному,
списку покупок и названию) и для ингредиентов (поиск по названию).
"""

from django_filters import rest_framework as filters

from .models import Ingredient, Recipe, Tag


class RecipeFilter(filters.FilterSet):
    """Фильтр для рецептов.

    Поддерживает фильтрацию:
    - по нескольким тегам (логика OR);
    - по автору;
    - по наличию в избранном / списке покупок;
    - по названию (частичное совпадение).
    """

    tags = filters.ModelMultipleChoiceFilter(
        queryset=Tag.objects.all(),
        field_name='tags__slug',
        to_field_name='slug',
        conjoined=False,
    )
    author = filters.NumberFilter(
        field_name='author__id',
        label='Фильтр по автору (ID)',
    )
    is_favorited = filters.NumberFilter(
        method='filter_is_favorited',
        label='Только избранные рецепты (1 для включения)',
    )
    is_in_shopping_cart = filters.NumberFilter(
        method='filter_is_in_shopping_cart',
        label='Только рецепты в списке покупок (1 для включения)',
    )
    name = filters.CharFilter(
        field_name='name',
        lookup_expr='icontains',
        label='Поиск по названию рецепта',
    )

    class Meta:
        model = Recipe
        fields = (
            'tags',
            'author',
            'is_favorited',
            'is_in_shopping_cart',
            'name',
        )

    def filter_is_favorited(self, queryset, name, value):
        """Фильтр по избранным рецептам текущего пользователя."""
        if value and self.request and self.request.user.is_authenticated:
            return queryset.filter(
                favorites__user=self.request.user
            ).distinct()
        return queryset

    def filter_is_in_shopping_cart(self, queryset, name, value):
        """Фильтр по рецептам в списке покупок текущего пользователя."""
        if value and self.request and self.request.user.is_authenticated:
            return queryset.filter(
                shopping_list__user=self.request.user
            ).distinct()
        return queryset


class IngredientFilter(filters.FilterSet):
    """Фильтр для ингредиентов: поиск с начала названия."""

    name = filters.CharFilter(
        field_name='name',
        lookup_expr='startswith',
        label='Поиск по названию ингредиента (с начала строки)',
    )

    class Meta:
        model = Ingredient
        fields = ('name',)
