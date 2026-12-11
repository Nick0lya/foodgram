"""Команда для загрузки тестовых пользователей из JSON."""
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()


class Command(BaseCommand):
    """Загрузка пользователей из JSON-файла."""

    help = 'Загрузка тестовых пользователей из data/users.json'

    def add_arguments(self, parser):
        """Регистрация аргументов командной строки."""
        parser.add_argument(
            '--file',
            type=str,
            default='data/users.json',
            help=(
                'Путь к JSON-файлу относительно '
                'корня проекта'
            ),
        )

    def handle(self, *args, **options):
        """Основной метод команды."""
        file_path = (
            settings.BASE_DIR.parent / options['file']
        )
        if not Path(file_path).exists():
            self.stdout.write(
                self.style.ERROR(
                    f'Файл {file_path} не найден'
                )
            )
            return

        with open(
            file_path, 'r', encoding='utf-8'
        ) as f:
            users_data = json.load(f)

        created_count = 0
        for data in users_data:
            username = data['username']
            try:
                User.objects.get(username=username)
                self.stdout.write(
                    self.style.WARNING(
                        f'Пользователь {username} '
                        f'уже существует'
                    )
                )
            except User.DoesNotExist:
                User.objects.create_user(
                    username=username,
                    email=data['email'],
                    password=data['password'],
                    first_name=data['first_name'],
                    last_name=data['last_name'],
                )
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Создан пользователь: '
                        f'{username}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово! Создано новых '
                f'пользователей: {created_count}'
            )
        )