"""Команда загрузки тегов из JSON-файла."""
from ._base_import import BaseImportCommand
from recipes.models import Tag


class Command(BaseImportCommand):
    """Загрузка тегов из JSON."""

    model = Tag
    default_file = 'data/tags.json'
    help = 'Загрузка тегов (по умолчанию: data/tags.json)'
