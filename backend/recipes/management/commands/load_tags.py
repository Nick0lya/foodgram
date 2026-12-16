"""Команда загрузки тегов из JSON-файла."""
from recipes.models import Tag

from ._base_import import BaseImportCommand


class Command(BaseImportCommand):
    """Загрузка тегов из JSON."""

    model = Tag
    default_file = 'data/tags.json'
    help = 'Загрузка тегов (по умолчанию: data/tags.json)'
