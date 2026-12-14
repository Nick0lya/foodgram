"""Настройки админ-панели для приложения recipes."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count
from django.utils.safestring import mark_safe

from .models import (
    Favorite, Follow, Ingredient, Recipe, RecipeIngredient,
    ShoppingList, Tag, User,)


# Пороги бинов времени приготовления блюда (мин).
FAST_LIMIT = 15
MEDIUM_LIMIT = 45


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
        return [('yes', 'Есть в рецептах'), ('no', 'Нет в рецептах')]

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

    def lookups(self, request, model_admin):
        queryset = model_admin.get_queryset(request)
        fast = queryset.filter(cooking_time__lte=FAST_LIMIT).count()
        medium = queryset.filter(
            cooking_time__gt=FAST_LIMIT,
            cooking_time__lte=MEDIUM_LIMIT,
        ).count()
        long = queryset.filter(cooking_time__gt=MEDIUM_LIMIT).count()
        return [
            ('fast', f'быстрее {FAST_LIMIT} мин ({fast})'),
            ('medium', f'до {MEDIUM_LIMIT} мин ({medium})'),
            ('long', f'долго ({long})'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'fast':
            return queryset.filter(cooking_time__lte=FAST_LIMIT)
        if self.value() == 'medium':
            return queryset.filter(
                cooking_time__gt=FAST_LIMIT,
                cooking_time__lte=MEDIUM_LIMIT,
            )
        if self.value() == 'long':
            return queryset.filter(cooking_time__gt=MEDIUM_LIMIT)
        return queryset


class HasRelatedObjectsFilter(admin.SimpleListFilter):
    """Базовый фильтр: есть ли связанные объекты."""

    related_field = None
    yes_label = None
    no_label = None

    def lookups(self, request, model_admin):
        return [('yes', self.yes_label), ('no', self.no_label)]

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(
                **{f'{self.related_field}__isnull': False}
            ).distinct()
        if self.value() == 'no':
            return queryset.filter(**{f'{self.related_field}__isnull': True})
        return queryset


class HasRecipesFilter(HasRelatedObjectsFilter):
    """Фильтр пользователей: есть ли рецепты."""

    title = 'Рецепты'
    parameter_name = 'has_recipes'
    related_field = 'recipes'
    yes_label = 'Есть рецепты'
    no_label = 'Нет рецептов'


class HasSubscriptionsFilter(HasRelatedObjectsFilter):
    """Фильтр пользователей: есть ли подписки."""

    title = 'Подписки'
    parameter_name = 'has_subscriptions'
    related_field = 'subscriptions'
    yes_label = 'Есть подписки'
    no_label = 'Нет подписок'


class HasFollowersFilter(HasRelatedObjectsFilter):
    """Фильтр пользователей: есть ли подписчики."""

    title = 'Подписчики'
    parameter_name = 'has_followers'
    related_field = 'author_subscriptions'
    yes_label = 'Есть подписчики'
    no_label = 'Нет подписчиков'


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Настройка админки для кастомной модели пользователя."""

    list_display = (
        'id', 'username', 'first_name', 'last_name', 'email',
        'avatar_preview', 'recipes_count', 'subscriptions_count',
        'followers_count', 'is_staff',
    )
    search_fields = ('email', 'username')
    list_filter = (
        'is_staff', 'is_superuser', 'is_active',
        HasRecipesFilter, HasSubscriptionsFilter, HasFollowersFilter,
    )
    ordering = ('-date_joined',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (
            'Персональная информация',
            {
                'fields': ('username', 'first_name', 'last_name', 'avatar',),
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
        """Аннотация для подсчёта рецептов, подписок и подписчиков."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            recipes_count_annotated=Count('recipes', distinct=True),
            subscriptions_count_annotated=Count(
                'subscriptions', distinct=True),
            followers_count_annotated=Count(
                'author_subscriptions', distinct=True),
        )

    @admin.display(description='Рецептов', ordering='recipes_count_annotated',)
    def recipes_count(self, user):
        return user.recipes_count_annotated

    @admin.display(description='Подписок',
                   ordering='subscriptions_count_annotated',)
    def subscriptions_count(self, user):
        return user.subscriptions_count_annotated

    @admin.display(description='Подписчиков',
                   ordering='followers_count_annotated',)
    def followers_count(self, user):
        return user.followers_count_annotated

    @admin.display(description='Аватар')
    @mark_safe
    def avatar_preview(self, user):
        """Миниатюра аватара пользователя."""
        if not user.avatar:
            return '—'
        return (
            f'<img src="{user.avatar.url}" '
            f'style="max-height: 60px; max-width: 60px; '
            f'border-radius: 50%;" alt="{user.username}">'
        )


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    """Админка для модели Follow (подписки)."""

    list_display = ('id', 'user', 'author')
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

    list_display = (
        'id', 'name', 'cooking_time', 'author', 'favorites_count',
        'ingredients_display', 'tags_display', 'image_preview',
    )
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
