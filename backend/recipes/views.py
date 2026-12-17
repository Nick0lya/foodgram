"""Представления приложения recipes."""
from django.http import Http404
from django.shortcuts import redirect

from .models import Recipe


def recipe_short_link(request, pk):
    """Редирект с короткой ссылки на страницу рецепта."""
    # if not Recipe.objects.filter(pk=pk).exists():
    #     raise Http404('Рецепт не найден.')
    recipe = Recipe.objects.filter(pk=pk).only('name').first()
    if recipe is None:
        raise Http404(f'Рецепт с id={pk} не найден.')
    return redirect(f'/recipes/{recipe.pk}/')
