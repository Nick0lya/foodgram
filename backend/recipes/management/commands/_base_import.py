"""Базовый класс для команд загрузки данных из JSON."""
import json

from django.conf import settings
from django.core.management.base import BaseCommand
# from django.db import transaction


class BaseImportCommand(BaseCommand):
    """Общий алгоритм загрузки данных из JSON-файла."""

    model = None
    default_file = None
    # fixture_name = None
    # unique_fields = ()
    # update_fields = ()

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default=self.default_file,
            help='Путь к JSON-файлу относительно корня проекта',
        )
        # parser.add_argument(
        #     '--clear',
        #     action='store_true',
        #     help='Удалить все существующие записи перед загрузкой',
        # )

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
        # try:
        #     if options['clear']:
        #         deleted_count, _ = (
        #             self.model.objects.all().delete()
        #         )
        #         self.stdout.write(
        #             self.style.WARNING(
        #                 f'Удалено {self.fixture_name}: '
        #                 f'{deleted_count}'
        #             )
        #         )
        #     with open(file_path, 'r', encoding='utf-8') as f:
        #         data = json.load(f)
        #
        #     created_count = 0
        #     updated_count = 0
        #
        #     with transaction.atomic():
        #         for item in data:
        #             lookup_kwargs = {
        #                 field: item[field]
        #                 for field in self.unique_fields
        #             }
        #             defaults = {
        #                 field: item[field]
        #                 for field in self.update_fields
        #             }
        #             _, created = (
        #                 self.model.objects.update_or_create(
        #                     **lookup_kwargs,
        #                     defaults=defaults,
        #                 )
        #             )
        #             if created:
        #                 created_count += 1
        #             else:
        #                 updated_count += 1
        #
        #     self.stdout.write(
        #         self.style.SUCCESS(
        #             f'Загружено {self.fixture_name}: '
        #             f'{created_count} создано, '
        #             f'{updated_count} обновлено '
        #             f'из файла {options["file"]}'
        #         )
        #     )
        # except FileNotFoundError:
        #     self.stdout.write(
        #         self.style.ERROR(
        #             f'Файл {file_path} не найден'
        #         )
        #     )
        # except Exception as error:
        #     self.stdout.write(
        #         self.style.ERROR(
        #             f'Ошибка загрузки '
        #             f'{self.fixture_name}: {error}'
        #         )
        #     )
