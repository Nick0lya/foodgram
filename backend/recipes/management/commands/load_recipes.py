"""Команда для загрузки тестовых рецептов из JSON."""

import json
import random
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from recipes.models import Ingredient, Recipe, RecipeIngredient, Tag

User = get_user_model()


class Command(BaseCommand):
    """Загрузка рецептов из JSON-файла."""

    help = 'Загрузка тестовых рецептов из data/recipes.json'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='data/recipes.json',
            help='Путь к JSON-файлу относительно корня проекта',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Удалить все существующие рецепты перед загрузкой',
        )

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR / options['file']
        if not Path(file_path).exists():
            self.stdout.write(self.style.ERROR(f'Файл {file_path} не найден'))
            return

        if options['clear']:
            Recipe.objects.all().delete()
            self.stdout.write(self.style.WARNING('Все рецепты удалены'))

        with open(file_path, 'r', encoding='utf-8') as f:
            recipes_data = json.load(f)

        users = list(User.objects.all())
        if not users:
            self.stdout.write(
                self.style.ERROR(
                    'Нет пользователей в БД. Сначала запустите load_users')
            )
            return

        # Создаем словари для поиска по slug и имени (в нижнем регистре)
        tags_by_slug = {tag.slug: tag.id for tag in Tag.objects.all()}
        ingredients_by_name = {
            ing.name.strip().lower(): ing.id
            for ing in Ingredient.objects.all()
        }

        created_count = 0
        for data in recipes_data:
            author = random.choice(users)

            recipe, is_created = Recipe.objects.get_or_create(
                name=data['name'],
                defaults={
                    'author': author,
                    'text': data['text'],
                    'cooking_time': data['cooking_time'],
                    'image': data.get('image', ''),
                }
            )

            if is_created:
                # 1. Привязка тегов (ищем по slug)
                tag_ids = []
                for tag_slug in data.get('tags', []):
                    if tag_slug in tags_by_slug:
                        tag_ids.append(tags_by_slug[tag_slug])
                    else:
                        self.stdout.write(
                            self.style.WARNING(
                                f"Тег '{tag_slug}' "
                                f"не найден для '{recipe.name}'")
                        )

                if tag_ids:
                    recipe.tags.set(tag_ids)

                # 2. Привязка ингредиентов (ищем по имени)
                recipe_ingredients = []
                for ing_data in data.get('ingredients', []):
                    ing_name = ing_data['name'].strip().lower()
                    if ing_name in ingredients_by_name:
                        recipe_ingredients.append(
                            RecipeIngredient(
                                recipe=recipe,
                                ingredient_id=ingredients_by_name[ing_name],
                                amount=ing_data['amount']
                            )
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(
                                f"Ингредиент '{ing_data['name']}' "
                                f"не найден для '{recipe.name}'")
                        )

                if recipe_ingredients:
                    RecipeIngredient.objects.bulk_create(recipe_ingredients)

                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Создан рецепт: {recipe.name} '
                        f'(Автор: {author.username})')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово! Создано новых рецептов: {created_count}')
        )
