"""Команда управления для загрузки тегов с полем ``popularity`` из JSON.

По умолчанию читает файл ``data/tags_pop.json`` относительно корня проекта.
После загрузки выводит топ-10 тегов по популярности.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from recipes.models import Tag


class Command(BaseCommand):
    """Загрузка тегов с учётом популярности из JSON."""

    help = 'Загрузка тегов из JSON (data/tags_pop.json)'

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default='data/tags_pop.json',
            help='Путь к JSON-файлу относительно корня проекта',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Удалить все существующие теги перед загрузкой',
        )

    def handle(self, *args, **options):
        """Основной метод: читает JSON, обновляет теги и выводит топ."""
        file_path = settings.BASE_DIR / options['file']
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

        required_fields = {'name', 'slug'}
        for index, item in enumerate(tags_data):
            missing = required_fields - set(item.keys())
            if missing:
                self.stdout.write(
                    self.style.ERROR(
                        f'В элементе #{index + 1} отсутствуют поля: '
                        f'{", ".join(missing)}'
                    )
                )
                return

        created = 0
        updated = 0
        for item in tags_data:
            _, is_created = Tag.objects.update_or_create(
                slug=item['slug'],
                defaults={
                    'name': item['name'],
                    'popularity': item.get('popularity', 0),
                },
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

        top_tags = Tag.objects.order_by('-popularity', 'name')[:10]
        if top_tags:
            self.stdout.write(
                self.style.SUCCESS('\nТоп-10 тегов по популярности:')
            )
            for tag in top_tags:
                self.stdout.write(f'  {tag.popularity:3d}  {tag.name}')
