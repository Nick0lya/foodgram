"""Базовый класс для команд загрузки данных из JSON."""
import json

from django.conf import settings
from django.core.management.base import BaseCommand


class BaseImportCommand(BaseCommand):
    """Общий алгоритм загрузки данных из JSON-файла."""

    model = None
    default_file = None

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default=self.default_file,
            help='Путь к JSON-файлу относительно корня проекта',
        )

    def handle(self, *args, **options):
        """Читает JSON и создаёт объекты модели одним запросом."""
        file_path = settings.BASE_DIR / options['file']
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        objects = [self.model(**item) for item in data]
        self.model.objects.bulk_create(objects, ignore_conflicts=True)

        self.stdout.write(
            self.style.SUCCESS(
                f'Загружено записей '
                f'({self.model._meta.verbose_name_plural.lower()}): '
                f'{len(objects)}'
            )
        )
