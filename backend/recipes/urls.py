# """Маршруты приложения recipes.

# Регистрирует ViewSet'ы для тегов, ингредиентов и рецептов
# с использованием DefaultRouter.
# """

# from django.urls import include, path
# from rest_framework.routers import DefaultRouter

# from .views import (
#     IngredientViewSet,
#     RecipeViewSet,
#     TagViewSet,
# )

# router = DefaultRouter()
# router.register('tags', TagViewSet, basename='tags')
# router.register(
#     'ingredients', IngredientViewSet, basename='ingredients'
# )
# router.register('recipes', RecipeViewSet, basename='recipes')

# urlpatterns = [
#     path('', include(router.urls)),
# ]


"""Маршруты приложения recipes."""
from django.urls import path

from .views import recipe_short_link


app_name = 'recipes'

urlpatterns = [
    path(
        's/<int:pk>/',
        recipe_short_link,
        name='recipe-short-link',
    ),
]
