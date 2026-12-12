"""View-классы API приложения api.

Содержит ViewSet'ы для тегов, ингредиентов и рецептов,
а также кастомные actions для избранного, списка покупок
и коротких ссылок.
"""

from django.db.models import Prefetch
from django.http import HttpResponse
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
# from .utils import get_short_link


# class CustomUserViewSet(UserViewSet):
class ExtendedUserViewSet(UserViewSet):
    """Расширенный вьюсет пользователей с подписками."""

    # def get_queryset(self):
    #     """Возвращает всех пользователей."""
    #     return User.objects.all()
    
    queryset = User.objects.all()
    pagination_class = RecipePagination
    # def get_permissions(self):
    #     """Определяет разрешения в зависимости от действия.

    #     - Регистрация (create) — доступны всем.
    #     - Список (list) — доступны всем.
    #     - Просмотр профиля (retrieve) — доступны всем.
    #     - Остальные действия — только аутентифицированным пользователям.
    #     """
    #     if self.action in ('list', 'retrieve', 'create'):
    #         return (AllowAny(),)
    #     return (IsAuthenticated(),)
    # pagination_class = RecipePagination
    permission_classes = (UserPermission,)

    # @action(
    #     detail=False,
    #     methods=('PUT', 'DELETE'),
    #     permission_classes=(IsAuthenticated,),
    #     url_path='me/avatar',
    # )
    # def avatar(self, request):
    #     """Установка и удаление аватара текущего пользователя."""
    #     if request.method == 'PUT':
    #         serializer = AvatarSerializer(
    #             data=request.data,
    #             context={'request': request},
    #         )
    #         serializer.is_valid(raise_exception=True)
    #         if request.user.avatar:
    #             request.user.avatar.delete(save=False)
    #         request.user.avatar = serializer.validated_data['avatar']
    #         request.user.save()
    #         return Response(
    #             {'avatar': request.user.avatar.url},
    #             status=status.HTTP_200_OK,
    #         )
    #     if request.user.avatar:
    #         request.user.avatar.delete(save=False)
    #         request.user.avatar = None
    #         request.user.save()
    #     return Response(status=status.HTTP_204_NO_CONTENT)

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

        # Здесь остаётся только PUT — основная логика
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
    # def subscribe(self, request, **kwargs):
    #     """Подписка на автора и отписка от него."""
    #     author_id = kwargs.get('pk') or kwargs.get('id')
    #     author = get_object_or_404(User, pk=author_id)
    #     if request.method == 'POST':
    #         if author == request.user:
    #             return Response(
    #                 {'errors': 'Нельзя подписаться на самого себя'},
    #                 status=status.HTTP_400_BAD_REQUEST,
    #             )
    #         _, created = Follow.objects.get_or_create(
    #             user=request.user,
    #             author=author,
    #         )
    #         if not created:
    #             return Response(
    #                 {'errors': 'Вы уже подписаны на этого автора'},
    #                 status=status.HTTP_400_BAD_REQUEST,
    #             )
    #         serializer = SubscribedAuthorSerializer(
    #             author,
    #             context={'request': request},
    #         )
    #         return Response(
    #             serializer.data, status=status.HTTP_201_CREATED
    #         )
    #     follow_item = Follow.objects.filter(
    #         user=request.user,
    #         author=author,
    #     ).first()
    #     if not follow_item:
    #         return Response(
    #             {'errors': 'Вы не подписаны на этого автора'},
    #             status=status.HTTP_400_BAD_REQUEST,
    #         )
    #     follow_item.delete()
    #     return Response(status=status.HTTP_204_NO_CONTENT)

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
        # follows = Follow.objects.filter(
        #     user=request.user,
        # ).select_related('author')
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

    # def get_queryset(self):
    #     """Фильтрация ингредиентов по началу названия."""
    #     queryset = Ingredient.objects.all()
    #     query = (
    #         self.request.query_params.get('name')
    #         or self.request.query_params.get('search')
    #     )
    #     if query:
    #         queryset = queryset.filter(name__istartswith=query)
    #     return queryset


class RecipeViewSet(viewsets.ModelViewSet):
    """ViewSet для рецептов.

    Поддерживает CRUD, фильтрацию, избранное, список покупок
    и получение короткой ссылки.
    """

    # queryset = Recipe.objects.all()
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

    # def get_queryset(self):
    #     """Оптимизация запросов и удаление дубликатов."""
    #     queryset = Recipe.objects.prefetch_related(
    #     Prefetch('recipe_ingredients', queryset=(
    #             RecipeIngredient.objects.select_related('ingredient')),
    #         ),
    #         'tags',
    #      ).select_related('author')
    #     return queryset.distinct()

    def get_serializer_class(self):
        """Выбор сериализатора в зависимости от действия."""
        if self.action in ('create', 'partial_update', 'update'):
            return RecipeCreateUpdateSerializer
        return RecipeReadSerializer

    def perform_create(self, serializer):
        """Автоматическое добавление автора при создании."""
        serializer.save(author=self.request.user)

    # def _return_full_recipe(self, recipe, status_code):
    #     """Возвращает полный объект рецепта через RecipeSerializer."""
    #     full_serializer = RecipeReadSerializer(
    #         recipe,
    #         context={'request': self.request},
    #     )
    #     return Response(full_serializer.data, status=status_code)

    # def _check_author_or_admin(self, recipe, request):
    #     """Проверка прав на изменение рецепта.

    #     Возвращает Response с ошибкой 403, если пользователь
    #     не является автором или администратором.
    #     Возвращает None, если права есть.
    #     """
    #     if (
    #         recipe.author != request.user
    #         and not request.user.is_staff
    #     ):
    #         return Response(
    #             {'errors': 'Вы не являетесь автором этого рецепта'},
    #             status=status.HTTP_403_FORBIDDEN,
    #         )
    #     return None

    # def create(self, request, *args, **kwargs):
    #     """Создание рецепта с возвратом полного объекта."""
    #     serializer = self.get_serializer(data=request.data)
    #     serializer.is_valid(raise_exception=True)
    #     self.perform_create(serializer)
    #     return self._return_full_recipe(
    #         serializer.instance,
    #         status.HTTP_201_CREATED,
    #     )

    # def update(self, request, *args, **kwargs):
    #     """Полное обновление рецепта с проверкой прав."""
    #     partial = kwargs.pop('partial', False)
    #     instance = self.get_object()
    #     error_response = self._check_author_or_admin(instance, request)
    #     if error_response:
    #         return error_response
    #     serializer = self.get_serializer(
    #         instance,
    #         data=request.data,
    #         partial=partial,
    #     )
    #     serializer.is_valid(raise_exception=True)
    #     self.perform_update(serializer)
    #     return self._return_full_recipe(
    #         instance, status.HTTP_200_OK
    #     )

    def create(self, request, *args, **kwargs):
        """Создание рецепта с возвратом полного объекта."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        read_serializer = RecipeReadSerializer(
            serializer.instance,
            context={'request': request},
        )
        return Response(
            read_serializer.data,
            status=status.HTTP_201_CREATED,
        )

    # def update(self, request, *args, **kwargs):
    #     """Полное обновление рецепта с проверкой прав."""
    #     partial = kwargs.pop('partial', False)
    #     instance = self.get_object()
    #     error_response = self._check_author_or_admin(
    #         instance, request
    #     )
    #     if error_response:
    #         return error_response
    #     serializer = self.get_serializer(
    #         instance,
    #         data=request.data,
    #         partial=partial,
    #     )
    #     serializer.is_valid(raise_exception=True)
    #     self.perform_update(serializer)
    #     read_serializer = RecipeReadSerializer(
    #         instance,
    #         context={'request': request},
    #     )
    #     return Response(
    #         read_serializer.data,
    #         status=status.HTTP_200_OK,
    #     )

    def update(self, request, *args, **kwargs):
        """Полное обновление рецепта."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        read_serializer = RecipeReadSerializer(
            instance,
            context={'request': request},
        )
        return Response(
            read_serializer.data,
            status=status.HTTP_200_OK,
        )

    def partial_update(self, request, *args, **kwargs):
        """Частичное обновление рецепта с проверкой прав."""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    # def destroy(self, request, *args, **kwargs):
    #     """Удаление рецепта с проверкой прав."""
    #     instance = self.get_object()
    #     error_response = self._check_author_or_admin(instance, request)
    #     if error_response:
    #         return error_response
    #     self.perform_destroy(instance)
    #     return Response(status=status.HTTP_204_NO_CONTENT)

    def destroy(self, request, *args, **kwargs):
        """Удаление рецепта."""
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=['GET'],
        url_path='get-link',
    )
    def get_short_link(self, request, pk=None):
        """Возвращает короткую ссылку на рецепт."""
        url = reverse('recipes:recipe-short-link', kwargs={'pk': pk},)
        return Response(
            {'short-link': request.build_absolute_uri(url)}
        )

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,),
        url_path='favorite',
    )
    def favorite(self, request, pk=None):
        """Добавление/удаление рецепта из избранного."""
        recipe = get_object_or_404(Recipe, pk=pk)
        if request.method == 'POST':
            _, created = Favorite.objects.get_or_create(
                user=request.user,
                recipe=recipe,
            )
            if not created:
                return Response(
                    {'errors': 'Рецепт уже добавлен в избранное'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer = ShortRecipeSerializer(
                recipe, context={'request': request}
            )
            return Response(
                serializer.data, status=status.HTTP_201_CREATED
            )
        favorite = Favorite.objects.filter(
            user=request.user,
            recipe=recipe,
        ).first()
        if not favorite:
            return Response(
                {'errors': 'Рецепт не в избранном'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        favorite.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,),
        url_path='shopping_cart',
    )
    def shopping_cart(self, request, pk=None):
        """Добавление/удаление рецепта из списка покупок."""
        recipe = get_object_or_404(Recipe, pk=pk)
        if request.method == 'POST':
            _, created = ShoppingList.objects.get_or_create(
                user=request.user,
                recipe=recipe,
            )
            if not created:
                return Response(
                    {
                        'errors': (
                            'Рецепт уже добавлен в список покупок'
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer = ShortRecipeSerializer(
                recipe, context={'request': request}
            )
            return Response(
                serializer.data, status=status.HTTP_201_CREATED
            )
        shopping_item = ShoppingList.objects.filter(
            user=request.user,
            recipe=recipe,
        ).first()
        if not shopping_item:
            return Response(
                {'errors': 'Рецепт не в списке покупок'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        shopping_item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=('GET',),
        permission_classes=(IsAuthenticated,),
        url_path='download_shopping_cart',
    )
    def download_shopping_cart(self, request):
        """Скачивание списка покупок в виде текстового файла."""
        shopping_items = ShoppingList.objects.filter(
            user=request.user,
        ).select_related('recipe')
        ingredients_dict = {}
        for item in shopping_items:
            recipe_ingredients = (
                item.recipe.recipe_ingredients
                .select_related('ingredient')
            )
            for recipe_ingredient in recipe_ingredients:
                ingredient = recipe_ingredient.ingredient
                key = (ingredient.name, ingredient.measurement_unit)
                ingredients_dict[key] = (
                    ingredients_dict.get(key, 0)
                    + recipe_ingredient.amount
                )
        response = HttpResponse(
            content_type='text/plain; charset=utf-8'
        )
        response['Content-Disposition'] = (
            'attachment; filename="shopping_list.txt"'
        )
        response.write('Список покупок:\n')
        response.write('-' * 40 + '\n')
        for (name, unit), amount in sorted(ingredients_dict.items()):
            response.write(f'{name} ({unit}) — {amount}\n')
        return response
