"""Команда управления для загрузки тегов из JSON-файла.

По умолчанию читает файл ``data/tags.json`` относительно корня проекта
(``settings.BASE_DIR``). Поддерживает очистку таблицы перед загрузкой.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from recipes.models import Tag


class Command(BaseCommand):
    """Загрузка тегов из JSON."""

    help = 'Загрузка тегов из JSON (по умолчанию: data/tags.json)'

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default='data/tags.json',
            help='Путь к JSON-файлу относительно корня проекта',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Удалить все существующие теги перед загрузкой',
        )

    def handle(self, *args, **options):
        """Основной метод: читает JSON и создаёт/обновляет объекты Tag."""
        file_path = settings.BASE_DIR.parent / options['file']
        if not Path(file_path).exists():
            self.stdout.write(
                self.style.ERROR(f'Файл {file_path} не найден')
            )
            return

        if options['clear']:
            deleted_count, _ = Tag.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(f'Удалено тегов: {deleted_count}')
            )

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tags_data = json.load(f)
        except json.JSONDecodeError as error:
            self.stdout.write(
                self.style.ERROR(f'Ошибка разбора JSON: {error}')
            )
            return

        created = 0
        updated = 0
        for item in tags_data:
            _, is_created = Tag.objects.update_or_create(
                slug=item['slug'],
                defaults={'name': item['name']},
            )
            if is_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Загрузка завершена: создано {created}, '
                f'обновлено {updated}, всего в файле {len(tags_data)}'
            )
        )
