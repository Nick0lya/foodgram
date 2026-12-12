"""Модели приложения recipes.

Содержит модели User, Follow, Tag, Ingredient, Recipe, RecipeIngredient,
UserRecipeBase, Favorite и ShoppingList.
"""

from django.contrib.auth.models import AbstractUser  # BaseUserManager
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models


MIN_COOKING_TIME = 1
MIN_INGREDIENT_AMOUNT = 1

class User(AbstractUser):
    """Кастомная модель пользователя.

    Вход осуществляется по email. Username используется как никнейм.
    """

    email = models.EmailField('Адрес e-mail', unique=True, max_length=254,)
    username = models.CharField(
        'Никнейм',
        unique=True,
        max_length=150,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9.@+-]+$',
                message=('Никнейм может содержать только'
                         'латинские буквы, цифры и символы @/./+/-/_'),
            ),
        ]
    )
    first_name = models.CharField('Имя', max_length=150)
    last_name = models.CharField('Фамилия', max_length=150)
    password = models.CharField('Пароль', max_length=254)
    avatar = models.ImageField(
        'Аватар',
        upload_to='users/avatars/',
        blank=True,
        null=True,
        default='users/avatars/default.jpg',
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    def save(self, *args, **kwargs):
        """Проверка обязательных полей перед сохранением."""
        if not self.email:
            raise ValueError('Поле email обязательно.')
        if not self.username:
            raise ValueError('Поле username обязательно.')
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ('username',)

    def __str__(self):
        return self.username[:20]


class Follow(models.Model):
    """Модель подписки одного пользователя на другого."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='subscriptions',  # вернет все подписки пользователя
        verbose_name='Подписчик',
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='author_fans',  # вернет всех подписчиков автора
        verbose_name='Автор',
    )

    class Meta:
        verbose_name = 'Подписка'
        verbose_name_plural = 'Подписки'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'author'],
                name='unique_follow',
            ),
            models.CheckConstraint(
                condition=~models.Q(user=models.F('author')),
                name='no_self_follow',
            ),
        ]

    def __str__(self):
        return (
            f'{self.user.username[:20]} подписан на '
            f'{self.author.username[:20]}'
        )


# ------------ Рецепты и Ко ----------------------------------
class Tag(models.Model):
    """Модель метки."""

    name = models.CharField('Метка', max_length=32, unique=True)
    slug = models.SlugField('Слаг', max_length=32, unique=True)
    # 2Kvichanskiy: Слаг — это уникальный строковый идентификатор, который
    # должен быть понятен человеку, а не только машине. Его могут использовать
    # не только в URL, но и, например, в запросах к базе данных (на уровне API)
    # вместо числового ID. 

    class Meta:
        verbose_name = 'Метка'
        verbose_name_plural = 'Метки'
        # ordering = ('-popularity', 'name')
        ordering = ('name',)

    def __str__(self):
        return self.name[:20]


# 2Kvichanskiy: термин "Ингредиент" по ТЗ, "Продукт" - нет.
class Ingredient(models.Model):
    """Модель ингредиента."""

    name = models.CharField('Ингредиент', max_length=128)
    measurement_unit = models.CharField('Единица измерения', max_length=64)

    class Meta:
        verbose_name = 'Ингредиент'
        verbose_name_plural = 'Ингредиенты'
        ordering = ('name',)
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'measurement_unit'],
                name='unique_ingredient',
            ),
        ]

    def __str__(self):
        return f'{self.name[:20]} ({self.measurement_unit})'


class Recipe(models.Model):
    """Модель рецепта."""

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Автор рецепта',
    )
    name = models.CharField('Название рецепта', max_length=256)
    image = models.ImageField('Изображение',
                              upload_to='recipes/',
                              max_length=500)
    text = models.TextField('Описание рецепта')
    ingredients = models.ManyToManyField(
        Ingredient,
        through='RecipeIngredient',
        verbose_name='Ингредиенты',
    )
    tags = models.ManyToManyField(
        Tag,
        verbose_name='Теги',
    )
    cooking_time = models.PositiveIntegerField(
        'Время приготовления (в мин.)',
        validators=[MinValueValidator(MIN_COOKING_TIME,)]
    )

    pub_date = models.DateTimeField('Дата публикации', auto_now_add=True)

    class Meta:
        verbose_name = 'Рецепт'
        verbose_name_plural = 'Рецепты'
        ordering = ('-pub_date', 'name')
        default_related_name = 'recipes'

    def __str__(self):
        return self.name[:50]


class RecipeIngredient(models.Model):
    """Промежуточная модель для связи рецепт-ингредиент."""

    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        verbose_name='Рецепт',
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        verbose_name='Ингредиент',
    )

    amount = models.PositiveIntegerField(
        'Количество',
        validators=[MinValueValidator(MIN_INGREDIENT_AMOUNT,)],
    )

    class Meta:
        verbose_name = 'Ингредиент в рецепте'
        verbose_name_plural = 'Ингредиенты в рецептах'
        constraints = [
            models.UniqueConstraint(
                fields=['recipe', 'ingredient'],
                name='unique_recipe_ingredient',
            ),
        ]
        default_related_name='recipe_ingredients'

    def __str__(self):
        return (
            f'{self.ingredient.name[:20]} - '
            f'{self.amount} {self.ingredient.measurement_unit}'
        )


class UserRecipeBase(models.Model):
    """Абстрактная модель связи пользователь-рецепт."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Пользователь',
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        verbose_name='Рецепт',
    )

    class Meta:
        abstract = True
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'recipe'],
                name='unique_%(class)s',
            ),
        ]

    def __str__(self):
        return f'{self.user.username[:20]} - {self.recipe.name[:50]}'


class Favorite(UserRecipeBase):
    """Модель избранного."""

    class Meta(UserRecipeBase.Meta):
        default_related_name = 'favorites'
        verbose_name = 'Избранное'
        verbose_name_plural = 'Избранное'


class ShoppingList(UserRecipeBase):
    """Модель списка покупок."""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='shopping_list',
        verbose_name='Пользователь',
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='purchases',
        verbose_name='Рецепт',
    )

    class Meta(UserRecipeBase.Meta):
        default_related_name = 'purchases'
        verbose_name = 'Список покупок'
        verbose_name_plural = 'Списки покупок'
