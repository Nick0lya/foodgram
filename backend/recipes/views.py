"""Представления приложения recipes."""
from django.http import Http404
from django.shortcuts import redirect

from .models import Recipe


def recipe_short_link(request, pk):
    """Редирект с короткой ссылки на страницу рецепта."""
    if not Recipe.objects.filter(pk=pk).exists():
        raise Http404('Рецепт не найден.')
    return redirect(f'/recipes/{pk}/')
