"""View-классы API приложения api.

Содержит ViewSet'ы для тегов, ингредиентов и рецептов,
а также кастомные actions для избранного, списка покупок
и коротких ссылок.
"""

from django.db.models import Prefetch
from django.http import FileResponse  # HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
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
from .permissions import IsAuthorOrReadOnly, UserPermission
from .serializers import (
    AvatarSerializer,
    UserWithSubscriptionSerializer,
    SubscribedAuthorSerializer,
    IngredientSerializer,
    RecipeCreateUpdateSerializer,
    RecipeReadSerializer,
    ShortRecipeSerializer,
    TagSerializer,
)
from recipes.models import (Favorite, Follow, Ingredient, Recipe,
                            RecipeIngredient, ShoppingList, Tag, User)


class ExtendedUserViewSet(UserViewSet):
    """Расширенный вьюсет пользователей с подписками."""

    queryset = User.objects.all()
    pagination_class = RecipePagination
    permission_classes = (UserPermission,)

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

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,),
    )
    def subscribe(self, request, id=None):
        """Подписка на автора и отписка от него."""
        if request.method == 'DELETE':
            deleted, _ = Follow.objects.filter(
                user=request.user,
                author_id=id,
            ).delete()
            if not deleted:
                raise ValidationError(
                    {'errors': 'Вы не подписаны на этого автора'}
                )
            return Response(status=status.HTTP_204_NO_CONTENT)

        # POST — подписка, здесь объект автора нужен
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
        url = reverse('recipes:recipe-short-link', kwargs={'pk': pk},)
        return Response(
            {'short-link': request.build_absolute_uri(url)}
        )

    def _toggle_recipe_in_collection(
        self, request, pk, model, added_msg, not_found_msg
    ):
        """Общий алгоритм добавления/удаления из коллекции."""
        if request.method == 'DELETE':
            deleted, _ = model.objects.filter(
                user=request.user,
                recipe_id=pk,
            ).delete()
            if not deleted:
                raise ValidationError(
                    {'errors': not_found_msg}
                )
            return Response(status=status.HTTP_204_NO_CONTENT)

        recipe = self.get_object()
        _, created = model.objects.get_or_create(
            user=request.user,
            recipe=recipe,
        )
        if not created:
            raise ValidationError(
                {'errors': (
                    f'Рецепт "{recipe.name}" {added_msg}'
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
            added_msg='уже добавлен в избранное',
            not_found_msg='Рецепт не в избранном',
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
            model=ShoppingList,
            added_msg='уже добавлен в список покупок',
            not_found_msg='Рецепт не в списке покупок',
        )

    @action(
        detail=False,
        methods=('GET',),
        permission_classes=(IsAuthenticated,),
        url_path='download_shopping_cart',
    )
    def download_shopping_cart(self, request):
        """Скачивание списка покупок в виде текстового файла."""
        shopping_items = (
            request.user.shopping_list.select_related('recipe')
        )
        ingredients_dict = {}
        for item in shopping_items:
            recipe_ingredients = (
                item.recipe.recipe_ingredients.select_related(
                    'ingredient'
                )
            )
            for recipe_ingredient in recipe_ingredients:
                ingredient = recipe_ingredient.ingredient
                key = (
                    ingredient.name,
                    ingredient.measurement_unit,
                )
                ingredients_dict[key] = (
                    ingredients_dict.get(key, 0)
                    + recipe_ingredient.amount
                )

        # lines = ['Список покупок:', '-' * 40]
        # for (name, unit), amount in sorted(ingredients_dict.items()):
        #     lines.append(f'{name} ({unit}) — {amount}')
        # text = '\n'.join(lines) + '\n'

        # return FileResponse(
        #     text,
        #     as_attachment=True,
        #     filename='shopping_list.txt',
        #     content_type='text/plain; charset=utf-8',
        # )
        lines = ['Список покупок:', '-' * 40]
        for (name, unit), amount in sorted(ingredients_dict.items()):
            lines.append(f'{name} ({unit}) — {amount}')
        text = '\n'.join(lines) + '\n'

        response = FileResponse(
            text,
            as_attachment=True,
            filename='shopping_list.txt',
            content_type='text/plain; charset=utf-8',
        )
        response.set_headers(text)
        return response
