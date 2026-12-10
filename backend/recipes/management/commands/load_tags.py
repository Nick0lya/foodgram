"""Команда загрузки тегов из JSON-файла."""
from recipes.models import Tag

from ._base_import import BaseImportCommand


class Command(BaseImportCommand):
    """Загрузка тегов из JSON."""

    model = Tag
    default_file = 'data/tags.json'
    fixture_name = 'тегов'
    help = (
        'Загрузка тегов '
        '(по умолчанию: data/tags.json)'
    )
