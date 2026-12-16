"""View-классы API приложения api.

Содержит ViewSet'ы для тегов, ингредиентов и рецептов,
а также кастомные actions для избранного, списка покупок
и коротких ссылок.
"""

from io import BytesIO

from django.db.models import Prefetch, Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.template.backends.django import DjangoTemplates
from django.urls import reverse
from django.utils import timezone
from djoser.views import UserViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response

from .filters import IngredientFilter, RecipeFilter
from .pagination import RecipePagination
# from .permissions import IsAuthorOrReadOnly, UserPermission
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    AvatarSerializer,
    SubscribedAuthorSerializer,
    IngredientSerializer,
    RecipeCreateUpdateSerializer,
    RecipeReadSerializer,
    ShortRecipeSerializer,
    TagSerializer,
)
# from .services import build_shopping_list_text
# from recipes.models import (Favorite, Follow, Ingredient, Recipe,
#                             RecipeIngredient, ShoppingList, Tag, User)
from recipes.models import (Favorite, Follow, Ingredient, Purchase, Recipe,
                            RecipeIngredient, Tag, User)

# Отдельный движок для текстовых отчётов: HTML-экранирование не нужно.
text_engine = DjangoTemplates({
    'NAME': 'text_reports',
    'DIRS': [],
    'APP_DIRS': False,
    'OPTIONS': {'autoescape': False},
})

HEADER = text_engine.from_string(
    'Список покупок от {{ date|date:"d.m.Y" }}'
)
INGREDIENT_LINE = text_engine.from_string(
    '{{ num }}. {{ name|capfirst }} ({{ unit }}) — {{ amount }}'
)
RECIPE_LINE = text_engine.from_string(
    '{{ num }}. «{{ name }}» — {{ author }}'
    '{% if tags %} (теги: {{ tags }}){% endif %}'
)
SEPARATOR = '-' * 40


class ExtendedUserViewSet(UserViewSet):
    """Расширенный вьюсет пользователей с подписками."""

    queryset = User.objects.all()
    pagination_class = RecipePagination
    # permission_classes = (UserPermission,)

    def get_permissions(self):
        """Для действия me требуется аутентификация."""
        if self.action == 'me':
            self.permission_classes = (IsAuthenticated,)
        return super().get_permissions()

    @action(
        detail=False,
        methods=('PUT', 'DELETE'),
        permission_classes=(IsAuthenticated,),
        url_path='me/avatar',
    )
    def avatar(self, request):
        """Установка и удаление аватара текущего пользователя."""
        if request.method == 'DELETE':
            if request.user.avatar:
                request.user.avatar.delete(save=False)
                request.user.avatar = None
                request.user.save()
            return Response(
                status=status.HTTP_204_NO_CONTENT
            )

        # Здесь только PUT — основная логика
        serializer = AvatarSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        if request.user.avatar:
            request.user.avatar.delete(save=False)
        request.user.avatar = (
            serializer.validated_data['avatar']
        )
        request.user.save()
        return Response(
            {'avatar': request.user.avatar.url},
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,),
    )
    def subscribe(self, request, id=None):
        """Подписка на автора и отписка от него."""
        if request.method == 'DELETE':
            # deleted, _ = Follow.objects.filter(
            #     user=request.user,
            #     author_id=id,
            # ).delete()
            # if not deleted:
            #     raise ValidationError(
            #         {'errors': 'Вы не подписаны на этого автора'}
            #     )
            get_object_or_404(Follow, user=request.user, author_id=id).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        # POST — подписка, здесь нужен объект автора
        author = self.get_object()
        if author == request.user:
            raise ValidationError(
                {'errors': 'Нельзя подписаться на самого себя'}
            )
        _, created = Follow.objects.get_or_create(
            user=request.user,
            author=author,
        )
        if not created:
            raise ValidationError(
                {'errors': (
                    f'Вы уже подписаны на автора {author.username}'
                )}
            )
        serializer = SubscribedAuthorSerializer(
            author,
            context={'request': request},
        )
        return Response(
            serializer.data, status=status.HTTP_201_CREATED
        )

    @action(
        detail=False,
        methods=('GET',),
        permission_classes=(IsAuthenticated,),
    )
    def subscriptions(self, request):
        """Список подписок текущего пользователя."""
        follows = (request.user.subscriptions.select_related('author'))
        authors = [follow.author for follow in follows]
        page = self.paginate_queryset(authors)
        serializer = SubscribedAuthorSerializer(
            page,
            many=True,
            context={'request': request},
        )
        return self.get_paginated_response(serializer.data)


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для тегов."""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = (AllowAny,)
    pagination_class = None


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для ингредиентов с поиском по названию."""

    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = (AllowAny,)
    pagination_class = None
    filter_backends = (DjangoFilterBackend,)
    filterset_class = IngredientFilter


class RecipeViewSet(viewsets.ModelViewSet):
    """ViewSet для рецептов.

    Поддерживает CRUD, фильтрацию, избранное, список покупок
    и получение короткой ссылки.
    """

    queryset = Recipe.objects.prefetch_related(
        Prefetch(
            'recipe_ingredients',
            queryset=(
                RecipeIngredient.objects.select_related(
                    'ingredient'
                )
            ),
        ),
        'tags',
    ).select_related('author')
    permission_classes = (
        IsAuthenticatedOrReadOnly,
        IsAuthorOrReadOnly,
    )
    filter_backends = (DjangoFilterBackend,)
    filterset_class = RecipeFilter
    pagination_class = RecipePagination

    def get_serializer_class(self):
        """Выбор сериализатора в зависимости от действия."""
        if self.action in ('create', 'partial_update', 'update'):
            return RecipeCreateUpdateSerializer
        return RecipeReadSerializer

    def perform_create(self, serializer):
        """Автоматическое добавление автора при создании."""
        serializer.save(author=self.request.user)

    @action(
        detail=True,
        methods=['GET'],
        url_path='get-link',
    )
    def get_short_link(self, request, pk=None):
        """Получение короткой ссылки на рецепт."""
        # url = reverse('recipes:recipe-short-link', kwargs={'pk': pk},)
        recipe = get_object_or_404(Recipe, pk=pk)
        url = reverse('recipes:recipe-short-link', args=[recipe.pk])
        return Response({'short-link': request.build_absolute_uri(url)})

    # def _toggle_recipe_in_collection(
    #     self, request, pk, model, added_msg, not_found_msg
    # ):
    def _toggle_recipe_in_collection(self, request, pk, model):
        """Общий алгоритм добавления/удаления из коллекции."""
        if request.method == 'DELETE':
            # deleted, _ = model.objects.filter(
            #     user=request.user,
            #     recipe_id=pk,
            # ).delete()
            # if not deleted:
            #     raise ValidationError(
            #         {'errors': not_found_msg}
            #     )
            get_object_or_404(model, user=request.user, recipe_id=pk).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        recipe = self.get_object()
        _, created = model.objects.get_or_create(
            user=request.user,
            recipe=recipe,
        )
        if not created:
            collection = model._meta.verbose_name.lower()
            raise ValidationError(
                {'errors': (
                    f'Рецепт "{recipe.name}" уже добавлен в {collection}'
                )}
            )
        serializer = ShortRecipeSerializer(
            recipe, context={'request': request}
        )
        return Response(
            serializer.data, status=status.HTTP_201_CREATED
        )

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,),
        url_path='favorite',
    )
    def favorite(self, request, pk=None):
        """Добавление/удаление рецепта из избранного."""
        return self._toggle_recipe_in_collection(
            request,
            pk,
            model=Favorite,
            # added_msg='уже добавлен в избранное',
            # not_found_msg='Рецепт не в избранном',
        )

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,),
        url_path='shopping_cart',
    )
    def shopping_cart(self, request, pk=None):
        """Добавление/удаление рецепта из списка покупок."""
        return self._toggle_recipe_in_collection(
            request,
            pk,
            # model=ShoppingList,
            model=Purchase,
            # added_msg='уже добавлен в список покупок',
            # not_found_msg='Рецепт не в списке покупок',
        )

    @action(
        detail=False,
        methods=('GET',),
        permission_classes=(IsAuthenticated,),
        url_path='download_shopping_cart',
    )
    def download_shopping_cart(self, request):
        """Скачивание списка покупок в виде текстового файла."""
        # text = build_shopping_list_text(request.user)
        items = request.user.purchases.select_related(
            'recipe__author',
        ).prefetch_related('recipe__tags')
        recipes = [item.recipe for item in items]
        ingredients = (
            RecipeIngredient.objects.filter(recipe__in=recipes)
            .values('ingredient__name', 'ingredient__measurement_unit')
            .annotate(amount=Sum('amount'))
            .order_by('ingredient__name')
        )
        # return '\n'.join([
        text = '\n'.join([
            HEADER.render({'date': timezone.localdate()}),
            SEPARATOR,
            'Продукты:',
            *[
                INGREDIENT_LINE.render({
                    'num': num,
                    'name': row['ingredient__name'],
                    'unit': row['ingredient__measurement_unit'],
                    'amount': row['amount'],
                })
                for num, row in enumerate(ingredients, start=1)
            ],
            SEPARATOR,
            'Рецепты:',
            *[
                RECIPE_LINE.render({
                    'num': num,
                    'name': recipe.name,
                    'author': recipe.author.username,
                    'tags': ', '.join(
                        tag.name for tag in recipe.tags.all()
                    ),
                })
                for num, recipe in enumerate(recipes, start=1)
            ],
            '',
        ])
        return FileResponse(
            # text,
            BytesIO(text.encode('utf-8')),
            as_attachment=True,
            filename='shopping_list.txt',
            # content_type='text/plain; charset=utf-8',
            content_type='text/plain',
        )
        # response.set_headers(text)
        # return response
