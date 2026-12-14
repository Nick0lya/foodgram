"""Маршруты приложения recipes."""
from django.urls import path

from .views import recipe_short_link


app_name = 'recipes'

urlpatterns = [
    path('s/<int:pk>/', recipe_short_link, name='recipe-short-link',),
]
