"""Команда управления для загрузки ингредиентов из JSON-файла.

По умолчанию читает файл ``data/ingredients.json`` относительно корня проекта
(``settings.BASE_DIR``). Поддерживает очистку таблицы перед загрузкой.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from recipes.models import Ingredient


class Command(BaseCommand):
    """Загрузка ингредиентов из JSON."""

    help = 'Загрузка ингредиентов (по умолчанию: data/ingredients.json)'

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default='data/ingredients.json',
            help='Путь к JSON-файлу относительно корня проекта',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Удалить все существующие ингредиенты перед загрузкой',
        )

    def handle(self, *args, **options):
        """Основной метод команды: читает JSON и создаёт объекты Ingredient."""
        file_path = settings.BASE_DIR.parent / options['file']
        if not Path(file_path).exists():
            self.stdout.write(
                self.style.ERROR(f'Файл {file_path} не найден')
            )
            return

        if options['clear']:
            deleted_count, _ = Ingredient.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(
                    f'Удалено ингредиентов: {deleted_count}'
                )
            )

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                ingredients_data = json.load(f)
        except json.JSONDecodeError as error:
            self.stdout.write(
                self.style.ERROR(f'Ошибка разбора JSON: {error}')
            )
            return

        ingredients = [
            Ingredient(
                name=item['name'],
                measurement_unit=item['measurement_unit'],
            )
            for item in ingredients_data
        ]
        created = Ingredient.objects.bulk_create(
            ingredients,
            ignore_conflicts=True,
        )
        self.stdout.write(
            self.style.SUCCESS(f'Загружено ингредиентов: {len(created)}')
        )
