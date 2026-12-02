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
        parser.add_argument(
            '--file',
            type=str,
            default='data/users.json',
            help='Путь к JSON-файлу относительно корня проекта',
        )

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR.parent / options['file']
        if not Path(file_path).exists():
            self.stdout.write(self.style.ERROR(f'Файл {file_path} не найден'))
            return

        with open(file_path, 'r', encoding='utf-8') as f:
            users_data = json.load(f)

        created_count = 0
        for data in users_data:
            username = data.pop('username')
            # Используем create_user для корректного хеширования пароля
            user, is_created = User.objects.get_or_create(username=username)
            if is_created:
                user.email = data['email']
                user.first_name = data['first_name']
                user.last_name = data['last_name']
                user.set_password(data['password'])
                user.save()
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Создан пользователь: {username}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Пользователь {username} уже существует')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Готово! Создано новых пользователей: {created_count}')
        )
