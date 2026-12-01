from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import (IsAuthenticated, AllowAny,
                                        IsAuthenticatedOrReadOnly)
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend

from .filters import RecipeFilter, IngredientFilter
from .models import Tag, Ingredient, Recipe, Favorite, ShoppingList
from .serializers import (
    TagSerializer,
    IngredientSerializer,
    RecipeSerializer,
    RecipeCreateUpdateSerializer,
    ShortRecipeSerializer,
)
from .permissions import IsAuthorOrAdminOrReadOnly
from .pagination import CustomPagination
from .utils import get_short_link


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
    #     queryset = Ingredient.objects.all()
    #     name = self.request.query_params.get('name')
    #     if name:
    #         # queryset = queryset.filter(name__istartswith=name)
    #         queryset = queryset.filter(name__startswith=name)
    #     return queryset
    
    def get_queryset(self):
        queryset = Ingredient.objects.all()
        # Проверяем и 'name', и 'search' для совместимости с фронтендом
        query = (self.request.query_params.get('name')
                 or self.request.query_params.get('search'))
        if query:
            # istartswith = нечувствительный к регистру поиск по началу строки
            queryset = queryset.filter(name__istartswith=query)
        return queryset

class RecipeViewSet(viewsets.ModelViewSet):
    """ViewSet для рецептов."""
    queryset = Recipe.objects.all()
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrAdminOrReadOnly)
    filter_backends = (DjangoFilterBackend,)
    # filterset_fields = ('tags__slug', 'author')
    filterset_class = RecipeFilter
    pagination_class = CustomPagination

    # --- Базовые переопределения ---
    def get_queryset(self):
        """Оптимизация запросов и удаление дубликатов."""
        queryset = super().get_queryset()
        # distinct() для избежания дубликатов при фильтрации по ManyToMany
        return queryset.distinct()

    def get_serializer_class(self):
        """Выбор сериализатора в зависимости от действия."""
        if self.action in ('create', 'partial_update', 'update'):
            return RecipeCreateUpdateSerializer
        return RecipeSerializer

    def perform_create(self, serializer):
        """Автоматическое добавление автора при создании."""
        serializer.save(author=self.request.user)

    # --- Вспомогательные методы ---
    def _return_full_recipe(self, recipe, status_code):
        """Возвращает полный объект рецепта."""
        full_serializer = RecipeSerializer(
            recipe,
            context={'request': self.request}
        )
        return Response(full_serializer.data, status=status_code)

    def _check_author_or_admin(self, recipe, request):
        """
        Проверка, является ли текущий пользователь автором рецепта или админом.
        Возвращает Response с ошибкой 403, если нет прав.
        Возвращает None, если права есть.
        """
        if recipe.author != request.user and not request.user.is_staff:
            return Response(
                {'errors': 'Вы не являетесь автором этого рецепта'},
                status=status.HTTP_403_FORBIDDEN
            )
        return None

    # --- CRUD --------------------------------
    def create(self, request, *args, **kwargs):
        """Создание рецепта с возвратом полного объекта."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return self._return_full_recipe(
            serializer.instance,
            status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        """Полное обновление рецепта с проверкой прав."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        error_response = self._check_author_or_admin(instance, request)
        if error_response:
            return error_response
        
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial
        )
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return self._return_full_recipe(instance, status.HTTP_200_OK)

    def partial_update(self, request, *args, **kwargs):
        """Частичное обновление рецепта с проверкой прав."""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """Удаление рецепта с проверкой прав."""
        instance = self.get_object()

        error_response = self._check_author_or_admin(instance, request)
        if error_response:
            return error_response

        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # --- Кастомные actions ---
    @action(
        detail=True,
        methods=('GET',),
        permission_classes=(AllowAny,),
        url_path='get-link'
    )
    def get_link(self, request, pk=None):
        """Получение короткой ссылки на рецепт."""
        recipe = get_object_or_404(Recipe, pk=pk)
        short_link = get_short_link(recipe.id, request)
        return Response(
            {'short-link': short_link},
            status=status.HTTP_200_OK
        )

    @action(  # --- Избранное ---
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,)
    )
    def favorite(self, request, pk=None):
        """Добавление/удаление рецепта из избранного."""
        recipe = get_object_or_404(Recipe, pk=pk)

        if request.method == 'POST':
            obj, created = Favorite.objects.get_or_create(
                user=request.user,
                recipe=recipe
            )
            if not created:
                return Response(
                    {'errors': 'Рецепт уже добавлен в избранное'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            serializer = ShortRecipeSerializer(
                recipe, context={'request': request})
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        elif request.method == 'DELETE':
            favorite = Favorite.objects.filter(
                user=request.user,
                recipe=recipe
            ).first()

            if not favorite:
                return Response(
                    {'errors': 'Рецепт не в избранном'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            favorite.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(  # --- Список покупок ---
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,)
    )
    def shopping_cart(self, request, pk=None):
        """Добавление/удаление рецепта из списка покупок."""
        recipe = get_object_or_404(Recipe, pk=pk)

        if request.method == 'POST':
            obj, created = ShoppingList.objects.get_or_create(
                user=request.user,
                recipe=recipe
            )
            if not created:
                return Response(
                    {'errors': 'Рецепт уже добавлен в список покупок'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            serializer = ShortRecipeSerializer(
                recipe, context={'request': request})
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        elif request.method == 'DELETE':
            shopping_item = ShoppingList.objects.filter(
                user=request.user,
                recipe=recipe
            ).first()

            if not shopping_item:
                return Response(
                    {'errors': 'Рецепт не в списке покупок'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            shopping_item.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(  # --- Выгрузка список покупок в файл ---
        detail=False,
        methods=('GET',),
        permission_classes=(IsAuthenticated,)
    )
    def download_shopping_cart(self, request):
        """Скачивание списка покупок в виде текстового файла."""
        shopping_items = ShoppingList.objects.filter(
            user=request.user
        ).select_related('recipe')

        ingredients_dict = {}
        for item in shopping_items:
            recipe_ingredients = item.recipe.recipe_ingredients.select_related(
                'ingredient'
            )
            for recipe_ingredient in recipe_ingredients:
                ingredient = recipe_ingredient.ingredient
                key = (ingredient.name, ingredient.measurement_unit)
                ingredients_dict[key] = (
                    ingredients_dict.get(key, 0) + recipe_ingredient.amount
                )

        response = HttpResponse(content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="shopping_list.txt"'
        response.write('Список покупок:\n')
        response.write('-' * 40 + '\n')
        for (name, unit), amount in sorted(ingredients_dict.items()):
            response.write(f'{name} ({unit}) — {amount}\n')

        return response
