"""Команда загрузки ингредиентов из JSON-файла."""
from ._base_import import BaseImportCommand
from recipes.models import Ingredient


class Command(BaseImportCommand):
    """Загрузка ингредиентов из JSON."""

    model = Ingredient
    default_file = 'data/ingredients.json'
    # fixture_name = 'ингредиентов'
    # unique_fields = ('name',)
    # update_fields = ('measurement_unit',)
    help = 'Загрузка ингредиентов (по умолчанию: data/ingredients.json)'
