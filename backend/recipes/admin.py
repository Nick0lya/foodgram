"""Настройки админ-панели для приложения recipes."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count
from django.utils.safestring import mark_safe

from .models import (
    # Favorite, Follow, Ingredient, Recipe, RecipeIngredient,
    # ShoppingList, Tag, User,)
    Favorite, Follow, Ingredient, Purchase, Recipe, RecipeIngredient,
    Tag, User,)


class RecipesCountMixin:
    """Миксин: аннотация количества связанных рецептов."""

    list_display = ('recipes_count',)

    def get_queryset(self, request):
        # queryset = super().get_queryset(request)
        # return queryset.annotate(recipes_count_annotated=Count('recipes'))
        recipes = super().get_queryset(request)
        return recipes.annotate(
            recipes_count_annotated=Count('recipes', distinct=True))

    @admin.display(
        description='Рецептов',
        ordering='recipes_count_annotated',
    )
    def recipes_count(self, recipes):
        return recipes.recipes_count_annotated

class HasRelatedObjectsFilter(admin.SimpleListFilter):
    """Базовый фильтр: есть ли связанные объекты."""

    related_field = None
    # yes_label = None
    # no_label = None
    # Готовые варианты фильтра: объявляются в наследниках полем класса.
    lookups_choices = ()
    # lookups_choices = None

    def lookups(self, request, model_admin):
        # if self.lookups_choices is not None:
        #     return self.lookups_choices
        # return [('yes', self.yes_label), ('no', self.no_label)]
        return self.lookups_choices

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(
                **{f'{self.related_field}__isnull': False}
            ).distinct()
        if self.value() == 'no':
            return queryset.filter(**{f'{self.related_field}__isnull': True})
        return queryset


# class UsedInRecipesFilter(admin.SimpleListFilter):
class UsedInRecipesFilter(HasRelatedObjectsFilter):
    """Фильтр ингредиентов: используются ли они в рецептах."""

    title = 'Использование в рецептах'
    parameter_name = 'used_in_recipes'
    related_field = 'recipes'
    lookups_choices = (('yes', 'Есть в рецептах'), ('no', 'Нет в рецептах'))

    # def lookups(self, request, model_admin):
    #     return [('yes', 'Есть в рецептах'), ('no', 'Нет в рецептах')]

    # def queryset(self, request, queryset):
    #     if self.value() == 'yes':
    #         return queryset.filter(
    #             recipes__isnull=False
    #         ).distinct()
    #     if self.value() == 'no':
    #         return queryset.filter(recipes__isnull=True)
    #     return queryset


class CookingTimeFilter(admin.SimpleListFilter):
    """Текстовая гистограмма по времени приготовления."""

    title = 'Время приготовления'
    parameter_name = 'cooking_time_bin'
    # Пороги бинов времени приготовления блюда (мин).
    # FAST_LIMIT = 15
    # MEDIUM_LIMIT = 45

    def __init__(self, request, params, model, model_admin):
        """Вычисляет пороги по текущему набору рецептов."""
        # queryset = model_admin.get_queryset(request)
        recipes = model_admin.get_queryset(request)
        times = list(
            recipes.order_by('cooking_time')
            .values_list('cooking_time', flat=True)
        )
        if times:
            count = len(times)
            self.min_cooking_time = times[0]
            self.fast_limit = times[count // 3]
            self.medium_limit = times[2 * count // 3]
            self.max_cooking_time = times[-1]
        else:
            self.min_cooking_time = None
            self.fast_limit = None
            self.medium_limit = None
            self.max_cooking_time = None
        super().__init__(request, params, model, model_admin)

    def get_ranges(self):
        """Диапазоны времени приготовления для вариантов фильтра."""
        if self.fast_limit is None:
            return {}
        return {
            'fast': (self.min_cooking_time, self.fast_limit),
            'medium': (self.fast_limit + 1, self.medium_limit),
            'long': (self.medium_limit + 1, self.max_cooking_time),
        }

    # def lookups(self, request, model_admin):
    #     queryset = model_admin.get_queryset(request)
    #     fast = queryset.filter(cooking_time__lte=self.FAST_LIMIT).count()
    #     medium = queryset.filter(
    #         cooking_time__gt=self.FAST_LIMIT,
    #         cooking_time__lte=self.MEDIUM_LIMIT,
    #     ).count()
    #     long = queryset.filter(cooking_time__gt=self.MEDIUM_LIMIT).count()
    #     return [
    #         ('fast', f'быстрее {self.FAST_LIMIT} мин ({fast})'),
    #         ('medium', f'до {self.MEDIUM_LIMIT} мин ({medium})'),
    #         ('long', f'долго ({long})'),
    #     ]

    def lookups(self, request, model_admin):
        """Возвращает варианты фильтра с количеством рецептов."""
        if self.fast_limit is None:
            return []
        # queryset = model_admin.get_queryset(request)
        recipes = model_admin.get_queryset(request)
        ranges = self.get_ranges()
        # fast = queryset.filter(cooking_time__lte=self.fast_limit).count()
        # medium = queryset.filter(
        #     cooking_time__gt=self.fast_limit,
        #     cooking_time__lte=self.medium_limit,
        # ).count()
        # long_ = queryset.filter(cooking_time__gt=self.medium_limit).count()
        fast = recipes.filter(cooking_time__range=ranges['fast']).count()
        medium = recipes.filter(
            cooking_time__range=ranges['medium']).count()
        long_ = recipes.filter(cooking_time__range=ranges['long']).count()
        return [
            ('fast', f'быстрые, до {self.fast_limit} мин ({fast})'),
            ('medium', f'средние, до {self.medium_limit} мин ({medium})'),
            ('long', f'долгие, больше {self.medium_limit} мин ({long_})'),
        ]


    # def queryset(self, request, queryset):
    #     if self.value() == 'fast':
    #         return queryset.filter(cooking_time__lte=self.FAST_LIMIT)
    #     if self.value() == 'medium':
    #         return queryset.filter(
    #             cooking_time__gt=self.FAST_LIMIT,
    #             cooking_time__lte=self.MEDIUM_LIMIT,
    #         )
    #     if self.value() == 'long':
    #         return queryset.filter(cooking_time__gt=self.MEDIUM_LIMIT)
    #     return queryset

    # def queryset(self, request, queryset):
    #     """Применяет выбранный фильтр к списку рецептов."""
    #     if self.fast_limit is None:
    #         return queryset
    #     if self.value() == 'fast':
    #         return queryset.filter(cooking_time__lte=self.fast_limit)
    #     if self.value() == 'medium':
    #         return queryset.filter(
    #             cooking_time__gt=self.fast_limit,
    #             cooking_time__lte=self.medium_limit,
    #         )
    #     if self.value() == 'long':
    #         return queryset.filter(cooking_time__gt=self.medium_limit)
    #     return queryset
    def queryset(self, request, recipes):
        """Фильтрует рецепты по выбранному диапазону времени."""
        ranges = self.get_ranges()
        value = self.value()
        if value not in ranges:
            return recipes
        return recipes.filter(cooking_time__range=ranges[value])


class HasRecipesFilter(HasRelatedObjectsFilter):
    """Фильтр пользователей: есть ли рецепты."""

    title = 'Рецепты'
    parameter_name = 'has_recipes'
    related_field = 'recipes'
    # yes_label = 'Есть рецепты'
    # no_label = 'Нет рецептов'
    lookups_choices = (('yes', 'Есть рецепты'), ('no', 'Нет рецептов'))


class HasSubscriptionsFilter(HasRelatedObjectsFilter):
    """Фильтр пользователей: есть ли подписки."""

    title = 'Подписки'
    parameter_name = 'has_subscriptions'
    related_field = 'subscriptions'
    # yes_label = 'Есть подписки'
    # no_label = 'Нет подписок'
    lookups_choices = (('yes', 'Есть подписки'), ('no', 'Нет подписок'))


class HasFollowersFilter(HasRelatedObjectsFilter):
    """Фильтр пользователей: есть ли подписчики."""

    title = 'Подписчики'
    parameter_name = 'has_followers'
    related_field = 'author_subscriptions'
    # yes_label = 'Есть подписчики'
    # no_label = 'Нет подписчиков'
    lookups_choices = (('yes', 'Есть подписчики'), ('no', 'Нет подписчиков'))


@admin.register(User)
# class UserAdmin(BaseUserAdmin):
class UserAdmin(RecipesCountMixin, BaseUserAdmin):
    """Настройка админки для кастомной модели пользователя."""

    # list_display = (
    #     'id', 'username', 'first_name', 'last_name', 'email',
    #     'avatar_preview', 'recipes_count', 'subscriptions_count',
    #     'followers_count', 'is_staff',
    # )
    list_display = (
        'id', 'username', 'first_name', 'last_name', 'email',
        'avatar_preview', *RecipesCountMixin.list_display,
        'subscriptions_count', 'followers_count', 'is_staff',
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
        """Дополняет аннотации миксина подписками и подписчиками."""
        # queryset = super().get_queryset(request)
        # return queryset.annotate(
        #     recipes_count_annotated=Count('recipes', distinct=True),
        #     subscriptions_count_annotated=Count(
        #         'subscriptions', distinct=True),
        #     followers_count_annotated=Count(
        #         'author_subscriptions', distinct=True),
        # )
        recipes = super().get_queryset(request)
        return recipes.annotate(
            subscriptions_count_annotated=Count(
                'subscriptions', distinct=True),
            followers_count_annotated=Count(
                'author_subscriptions', distinct=True),
        )

    # @admin.display(
    #     description='Рецептов', ordering='recipes_count_annotated',
    # )
    # def recipes_count(self, user):
    #     return user.recipes_count_annotated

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

    # list_display = ('id', 'name', 'slug', 'recipes_count')
    list_display = ('id', 'name', 'slug', *RecipesCountMixin.list_display)
    search_fields = ('name',)


@admin.register(Ingredient)
class IngredientAdmin(RecipesCountMixin, admin.ModelAdmin):
    """Админка для модели Ingredient."""

    # list_display = ('id', 'name', 'measurement_unit', 'recipes_count',)
    list_display = (
        'id', 'name', 'measurement_unit', *RecipesCountMixin.list_display,
    )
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
        """Аннотирует список рецептов количеством в избранном."""
        # queryset = super().get_queryset(request)
        # return queryset.annotate(
        #     favorites_count_annotated=Count(
        #         'favorites', distinct=True
        #     ),
        # )
        recipes = super().get_queryset(request)
        return recipes.annotate(
            favorites_count_annotated=Count('favorites', distinct=True))

    @admin.display(
        description='В избранном',
        ordering='favorites_count_annotated',
    )
    def favorites_count(self, recipe):
        return recipe.favorites_count_annotated

    @admin.display(description='Продукты')
    @mark_safe
    def ingredients_display(self, recipe):
        """HTML-список ингредиентов рецепта столбиком."""
        # items = ', '.join(
        items = '<br>'.join(
            f'{ri.ingredient.name} ({ri.amount} '
            f'{ri.ingredient.measurement_unit})'
            for ri in recipe.recipe_ingredients.all()
        )
        return items or '—'

    @admin.display(description='Теги')
    @mark_safe
    def tags_display(self, recipe):
        """Список тегов рецепта столбиком."""
        # return ', '.join(tag.name for tag in recipe.tags.all()) or '—'
        return '<br>'.join(tag.name for tag in recipe.tags.all()) or '—'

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


# @admin.register(Favorite, ShoppingList)
@admin.register(Favorite, Purchase)
class FavoriteAdmin(admin.ModelAdmin):
    """Админка для моделей Favorite и Purchase."""

    list_display = ('id', 'user', 'recipe')
    search_fields = ('user__username', 'recipe__name')
