from django_filters import rest_framework as filters
from .models import Recipe, Ingredient, Tag


class RecipeFilter(filters.FilterSet):
    """Фильтр для рецептов по нескольким тегам (логика OR)."""

    # tags = filters.BaseInFilter(
    #     field_name='tags__slug',
    #     lookup_expr='in',
    #     label='Фильтр по тегам (slug, можно указать несколько [OR])'
    # )
    # ModelMultipleChoiceFilter корректно обрабатывает ?tags=x&tags=y
    # conjoined=False означает логику OR (хотя бы один тег из списка)
    tags = filters.ModelMultipleChoiceFilter(
        queryset=Tag.objects.all(),
        field_name='tags__slug',
        to_field_name='slug',
        conjoined=False,  # False = OR, True = AND
    )
    author = filters.NumberFilter(
        field_name='author__id',
        label='Фильтр по автору (ID)'
    )
    is_favorited = filters.NumberFilter(
        method='filter_is_favorited',
        label='Только избранные рецепты (1 для включения)'
    )
    is_in_shopping_cart = filters.NumberFilter(
        method='filter_is_in_shopping_cart',
        label='Только рецепты в списке покупок (1 для включения)'
    )
    name = filters.CharFilter(
        field_name='name',
        lookup_expr='icontains',
        label='Поиск по названию рецепта'
    )

    class Meta:
        model = Recipe
        fields = ('tags', 'author', 'is_favorited',
                  'is_in_shopping_cart', 'name')

    def filter_is_favorited(self, queryset, name, value):
        """Фильтр по избранным рецептам текущего пользователя."""
        if value and self.request and self.request.user.is_authenticated:
            return queryset.filter(
                favorites__user=self.request.user).distinct()
        return queryset

    def filter_is_in_shopping_cart(self, queryset, name, value):
        """Фильтр по рецептам в списке покупок текущего пользователя."""
        if value and self.request and self.request.user.is_authenticated:
            return queryset.filter(
                shopping_list__user=self.request.user).distinct()
        return queryset


class IngredientFilter(filters.FilterSet):
    """Фильтр для ингредиентов: поиск с начала названия (с учетом регистра)."""

    name = filters.CharFilter(
        field_name='name',
        # lookup_expr='istartswith',
        lookup_expr='startswith',
        label='Поиск по названию ингредиента (с начала строки)'
    )

    class Meta:
        model = Ingredient
        fields = ('name',)

    # name = django_filters.CharFilter(
    #     field_name='name',
    #     lookup_expr='startswith',
    # )

    # class Meta:
    #     model = Ingredient
    #     fields = ('name',)