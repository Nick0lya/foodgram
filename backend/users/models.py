"""Модели приложения users.

Содержит кастомную модель User с менеджером UserManager,
а также модель Follow для подписок между пользователями.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models


class UserManager(BaseUserManager):
    """Кастомный менеджер для модели пользователя."""

    def create_user(
        self, email, username, password=None, **extra_fields
    ):
        """Создание обычного пользователя."""
        if not email:
            raise ValueError('Email обязателен для заполнения')
        if not username:
            raise ValueError(
                'Имя пользователя обязательно для заполнения'
            )
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email, username, password=None, **extra_fields
    ):
        """Создание суперпользователя."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if extra_fields.get('is_staff') is not True:
            raise ValueError(
                'Суперпользователь должен иметь is_staff=True.'
            )
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(
                'Суперпользователь должен иметь is_superuser=True.'
            )
        return self.create_user(email, username, password, **extra_fields)


class User(AbstractUser):
    """Кастомная модель пользователя.

    Вход осуществляется по email. Username используется как никнейм.
    """

    email = models.EmailField(
        'Адрес e-mail',
        unique=True,
        max_length=254,
    )
    username = models.CharField(
        'Уникальный никнейм',
        unique=True,
        max_length=150,
        validators=[UnicodeUsernameValidator()],
    )
    first_name = models.CharField('Имя', max_length=150)
    last_name = models.CharField('Фамилия', max_length=150)
    avatar = models.ImageField(
        'Аватар',
        upload_to='users/avatars/',
        blank=True,
        null=True,
        default='users/avatars/default.jpg',
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    objects = UserManager()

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
        unique_together = ('user', 'author')
        constraints = [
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
