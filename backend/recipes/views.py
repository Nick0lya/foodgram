# """Представления приложения recipes."""
# from django.shortcuts import get_object_or_404, redirect

# from .models import Recipe


# def recipe_short_link(request, pk):
#     """Редирект с короткой ссылки на страницу рецепта."""
#     recipe = get_object_or_404(Recipe, pk=pk)
#     return redirect(f'/recipes/{recipe.pk}/')

"""Представления приложения recipes."""
from django.http import Http404
from django.shortcuts import redirect

from .models import Recipe


def recipe_short_link(request, pk):
    """Редирект с короткой ссылки на страницу рецепта."""
    if not Recipe.objects.filter(pk=pk).exists():
        raise Http404('Рецепт не найден.')
    return redirect(f'/recipes/{pk}/')
