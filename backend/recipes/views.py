"""Представления приложения recipes."""
from django.shortcuts import get_object_or_404, redirect
# from rest_framework import viewsets

from .models import Recipe


def recipe_short_link(request, pk):
    """Редирект с короткой ссылки на страницу рецепта."""
    recipe = get_object_or_404(Recipe, pk=pk)
    return redirect(f'/recipes/{recipe.pk}/')


# class ShortLinkRedirectView(viewsets.GenericViewSet):
#     """Редирект с короткой ссылки на рецепт."""

#     def retrieve(self, request, recipe_id=None):
#         """Обрабатывает переход по короткой ссылке."""
#         recipe = get_object_or_404(Recipe, pk=recipe_id)
#         return redirect('recipes:recipe-short-link', pk=recipe.pk)
