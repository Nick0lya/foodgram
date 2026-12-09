"""Настройки админ-панели для приложения recipes."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count
from django.utils.safestring import mark_safe

from .models import (Favorite, Follow, Ingredient, Recipe, RecipeIngredient,
    ShoppingList, Tag, User,)


class RecipesCountMixin:
    """Миксин: аннотация количества связанных рецептов."""

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(
            recipes_count_annotated=Count(
                'recipes', distinct=True
            ),
        )

    @admin.display(
        description='Рецептов',
        ordering='recipes_count_annotated',
    )
    def recipes_count(self, recipes):
        return recipes.recipes_count_annotated


class UsedInRecipesFilter(admin.SimpleListFilter):
    """Фильтр ингредиентов: используются ли они в рецептах."""

    title = 'Использование в рецептах'
    parameter_name = 'used_in_recipes'

    def lookups(self, request, model_admin):
        return [('yes', 'Есть в рецептах'), ('no', 'Нет в рецептах'),]

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(
                recipes__isnull=False
            ).distinct()
        if self.value() == 'no':
            return queryset.filter(recipes__isnull=True)
        return queryset


class CookingTimeFilter(admin.SimpleListFilter):
    """Текстовая гистограмма по времени приготовления."""

    title = 'Время приготовления'
    parameter_name = 'cooking_time_bin'
    # Пороги бинов (мин).
    FAST_LIMIT = 15
    MEDIUM_LIMIT = 45

    def lookups(self, request, model_admin):
        queryset = model_admin.get_queryset(request)
        fast = queryset.filter(cooking_time__lte=self.FAST_LIMIT).count()
        medium = queryset.filter(
            cooking_time__gt=self.FAST_LIMIT,
            cooking_time__lte=self.MEDIUM_LIMIT,
        ).count()
        long = queryset.filter(cooking_time__gt=self.MEDIUM_LIMIT).count()
        return [
            ('fast', f'быстрее {self.FAST_LIMIT} мин ({fast})'),
            ('medium', f'до {self.MEDIUM_LIMIT} мин ({medium})'),
            ('long', f'долго ({long})'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'fast':
            return queryset.filter(cooking_time__lte=self.FAST_LIMIT)
        if self.value() == 'medium':
            return queryset.filter(
                cooking_time__gt=self.FAST_LIMIT,
                cooking_time__lte=self.MEDIUM_LIMIT,
            )
        if self.value() == 'long':
            return queryset.filter(cooking_time__gt=self.MEDIUM_LIMIT)
        return queryset


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Настройка админки для кастомной модели пользователя."""

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'recipes_count',
        'followers_count',
        'is_staff',
    )
    search_fields = ('email', 'username')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    ordering = ('-date_joined',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (
            'Персональная информация',
            {
                'fields': (
                    'username',
                    'first_name',
                    'last_name',
                    'avatar',
                ),
            },
        ),
        (
            'Разрешения',
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                ),
            },
        ),
        (
            'Важные даты',
            {'fields': ('last_login', 'date_joined')},
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': (
                    'email',
                    'username',
                    'first_name',
                    'last_name',
                    'password1',
                    'password2',
                ),
            },
        ),
    )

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
    search_fields = ('user__username', 'author__username')
    list_filter = ('author',)


@admin.register(Tag)
class TagAdmin(RecipesCountMixin, admin.ModelAdmin):
    """Админка для модели Tag."""

    list_display = ('id', 'name', 'slug', 'recipes_count')
    search_fields = ('name',)


@admin.register(Ingredient)
class IngredientAdmin(RecipesCountMixin, admin.ModelAdmin):
    """Админка для модели Ingredient."""

    list_display = ('id', 'name', 'measurement_unit', 'recipes_count',)
    search_fields = ('name', 'measurement_unit')
    list_filter = ('measurement_unit', UsedInRecipesFilter)


class RecipeIngredientInline(admin.TabularInline):
    """Inline для ингредиентов рецепта."""

    model = RecipeIngredient
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    """Админка для модели Recipe."""

    list_display = ('id', 'name', 'cooking_time', 'author', 'favorites_count',
        'ingredients_display', 'tags_display', 'image_preview',)
    search_fields = ('name', 'author__username',
                     'tags__name', 'ingredients__name',)
    list_filter = ('tags', 'author', CookingTimeFilter)
    inlines = (RecipeIngredientInline,)

    def get_queryset(self, request):
        """Аннотирует queryset количеством в избранном."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            favorites_count_annotated=Count(
                'favorites', distinct=True
            ),
        )

    @admin.display(
        description='В избранном',
        ordering='favorites_count_annotated',
    )
    def favorites_count(self, recipe):
        return recipe.favorites_count_annotated

    @admin.display(description='Продукты')
    @mark_safe
    def ingredients_display(self, recipe):
        """HTML-список ингредиентов рецепта."""
        items = ', '.join(
            f'{ri.ingredient.name} ({ri.amount} '
            f'{ri.ingredient.measurement_unit})'
            for ri in recipe.recipe_ingredients.all()[:5]
        )
        return items or '—'

    @admin.display(description='Теги')
    def tags_display(self, recipe):
        """Список тегов рецепта."""
        return ', '.join(tag.name for tag in recipe.tags.all()) or '—'

    @admin.display(description='Картинка')
    @mark_safe
    def image_preview(self, recipe):
        """Миниатюра изображения рецепта."""
        if not recipe.image:
            return '—'
        return (
            f'<img src="{recipe.image.url}" '
            f'style="max-height: 60px; max-width: 100px;" '
            f'alt="{recipe.name}">'
        )


@admin.register(Favorite, ShoppingList)
class FavoriteAdmin(admin.ModelAdmin):
    """Админка для моделей Favorite и ShoppingList."""

    list_display = ('id', 'user', 'recipe')
    search_fields = ('user__username', 'recipe__name')

