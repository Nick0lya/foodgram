"""Команда загрузки ингредиентов из JSON-файла."""
from recipes.models import Ingredient

from ._base_import import BaseImportCommand


class Command(BaseImportCommand):
    """Загрузка ингредиентов из JSON."""

    model = Ingredient
    default_file = 'data/ingredients.json'
    fixture_name = 'ингредиентов'
    help = (
        'Загрузка ингредиентов '
        '(по умолчанию: data/ingredients.json)'
    )
