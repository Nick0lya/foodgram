"""Базовый класс для команд загрузки данных из JSON."""
import json

from django.conf import settings
from django.core.management.base import BaseCommand


class BaseImportCommand(BaseCommand):
    """Общий алгоритм загрузки данных из JSON-файла."""

    model = None
    default_file = None
    fixture_name = None

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default=self.default_file,
            help=(
                'Путь к JSON-файлу относительно корня '
                'проекта'
            ),
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help=(
                'Удалить все существующие записи перед '
                'загрузкой'
            ),
        )

    def handle(self, *args, **options):
        """Читает JSON и создаёт объекты модели."""
        file_path = settings.BASE_DIR.parent / options['file']
        try:
            if options['clear']:
                deleted_count, _ = (
                    self.model.objects.all().delete()
                )
                self.stdout.write(
                    self.style.WARNING(
                        f'Удалено {self.fixture_name}: '
                        f'{deleted_count}'
                    )
                )
            with open(
                file_path, 'r', encoding='utf-8'
            ) as f:
                data = json.load(f)
            objects = [
                self.model(**item) for item in data
            ]
            created = self.model.objects.bulk_create(
                objects,
                ignore_conflicts=True,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f'Загружено {self.fixture_name}: '
                    f'{len(created)} '
                    f'из файла {options["file"]}'
                )
            )
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(
                    f'Файл {file_path} не найден'
                )
            )
        except Exception as error:
            self.stdout.write(
                self.style.ERROR(
                    f'Ошибка загрузки '
                    f'{self.fixture_name}: {error}'
                )
            )
