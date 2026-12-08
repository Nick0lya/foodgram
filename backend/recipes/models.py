"""Модели приложения recipes.

Содержит модели Tag, Ingredient, Recipe, RecipeIngredient,
Favorite, ShoppingList и Follow.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# from .managers import UserManager


# class UserManager(BaseUserManager):
#     """Кастомный менеджер для модели пользователя."""

#     def create_user(
#         self, email, username, password=None, **extra_fields
#     ):
#         """Создание обычного пользователя."""
#         if not email:
#             raise ValueError('Email обязателен для заполнения')
#         if not username:
#             raise ValueError(
#                 'Имя пользователя обязательно для заполнения'
#             )
#         email = self.normalize_email(email)
#         user = self.model(email=email, username=username, **extra_fields)
#         user.set_password(password)
#         user.save(using=self._db)
#         return user

#     def create_superuser(
#         self, email, username, password=None, **extra_fields
#     ):
#         """Создание суперпользователя."""
#         extra_fields.setdefault('is_staff', True)
#         extra_fields.setdefault('is_superuser', True)
#         if extra_fields.get('is_staff') is not True:
#             raise ValueError(
#                 'Суперпользователь должен иметь is_staff=True.'
#             )
#         if extra_fields.get('is_superuser') is not True:
#             raise ValueError(
#                 'Суперпользователь должен иметь is_superuser=True.'
#             )
#         return self.create_user(email, username, password, **extra_fields)


class UserManager(BaseUserManager):
    """Менеджер кастомной модели пользователя."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('Поле email обязательно.')
        if not extra_fields.get('username'):
            raise ValueError('Поле username обязательно.')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(
        self, email, password=None, **extra_fields
    ):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(
            email, password, **extra_fields
        )

    def create_superuser(
        self, email, password=None, **extra_fields
    ):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if extra_fields.get('is_staff') is not True:
            raise ValueError('is_staff должен быть True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('is_superuser должен быть True.')
        return self._create_user(
            email, password, **extra_fields
        )


class User(AbstractUser):
    """Кастомная модель пользователя.

    Вход осуществляется по email. Username используется как никнейм.
    """

    email = models.EmailField('Адрес e-mail', unique=True, max_length=254,)
    username = models.CharField(
        'Никнейм',
        unique=True,
        max_length=150,
        validators=[UnicodeUsernameValidator()],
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
    objects = UserManager()

    USERNAME_FIELD = 'email'
    # REQUIRED_FIELDS = ['username', 'first_name', 'last_name', 'password']
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    # objects = UserManager()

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
        related_name='follower',
        verbose_name='Подписчик',
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='following',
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
    """Модель тега."""

    name = models.CharField('Тег', max_length=32, unique=True)
    slug = models.SlugField('Слаг тега', max_length=32, unique=True)
    # popularity = models.PositiveIntegerField(default=0, db_index=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        # ordering = ('-popularity', 'name')
        ordering = ('name',)

    def __str__(self):
        return self.name[:20]


# 2Kvichanskiy: термин "Ингредиент" по ТЗ, "Продукт" - нет.
class Ingredient(models.Model):
    """Модель ингредиента."""

    name = models.CharField('Ингредиент', max_length=128)
    measurement_unit = models.CharField(
        'Единица измерения', max_length=64
    )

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
        indexes = [models.Index(fields=['name']),]

    def __str__(self):
        return f'{self.name[:20]} ({self.measurement_unit})'


class Recipe(models.Model):
    """Модель рецепта."""

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='recipes',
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
        related_name='recipes',
        verbose_name='Ингредиенты',
    )
    tags = models.ManyToManyField(
        Tag,
        related_name='recipes',
        verbose_name='Теги',
    )
    cooking_time = models.PositiveIntegerField(
        'Время приготовления (в мин.)',
        validators=[
            MinValueValidator(
                1,
                message='Время приготовления должно быть больше 0',
            ),
            MaxValueValidator(
                259200,
                message='Время приготовления не может превышать 180 дней',
            ),
        ],
    )
    pub_date = models.DateTimeField('Дата публикации', auto_now_add=True)

    class Meta:
        verbose_name = 'Рецепт'
        verbose_name_plural = 'Рецепты'
        ordering = ('-pub_date', '-id')
        # constraints = [
        #     models.UniqueConstraint(
        #         fields=['name', 'author'],
        #         name='unique_recipe_name_author',
        #     ),
        # ]

    def __str__(self):
        return self.name[:50]


class RecipeIngredient(models.Model):
    """Промежуточная модель для связи рецепт-ингредиент."""

    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='recipe_ingredients',
        verbose_name='Рецепт',
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        related_name='recipe_ingredients',
        verbose_name='Ингредиент',
    )
    amount = models.DecimalField(
        'Количество',
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(
                0.1,
                message='Количество должно быть больше 0',
            ),
        ],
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

    def __str__(self):
        return (
            f'{self.ingredient.name[:20]} - '
            f'{self.amount} {self.ingredient.measurement_unit}'
        )


class Favorite(models.Model):
    """Модель избранного."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='favorites',
        verbose_name='Пользователь',
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='favorites',
        verbose_name='Рецепт',
    )

    class Meta:
        verbose_name = 'Избранное'
        verbose_name_plural = 'Избранное'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'recipe'],
                name='unique_favorite',
            ),
        ]

    def __str__(self):
        return f'{self.user.username[:20]} - {self.recipe.name[:50]}'


class ShoppingList(models.Model):
    """Модель списка покупок."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='purchases',
        verbose_name='Пользователь',
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='shopping_list',
        verbose_name='Рецепт',
    )

    class Meta:
        verbose_name = 'Список покупок'
        verbose_name_plural = 'Списки покупок'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'recipe'],
                name='unique_shopping_list',
            ),
        ]

    def __str__(self):
        return f'{self.user.username[:20]} - {self.recipe.name[:50]}'
