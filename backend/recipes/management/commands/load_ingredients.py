import json
from django.core.management.base import BaseCommand
from recipes.models import Ingredient


class Command(BaseCommand):
    help = 'Загрузка ингредиентов из JSON файла'

    def handle(self, *args, **kwargs):
        try:
            # Путь относительно BASE_DIR (корень репозитория)
            with open('../data/ingredients.json', 'r', encoding='utf-8') as f:
                ingredients_data = json.load(f)

                ingredients = []
                for item in ingredients_data:
                    ingredients.append(
                        Ingredient(
                            name=item['name'],
                            measurement_unit=item['measurement_unit']
                        )
                    )

                # Bulk create для производительности
                Ingredient.objects.bulk_create(
                    ingredients, ignore_conflicts=True)

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Успешно загружено {len(ingredients)} ингредиентов'
                    )
                )
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR('Файл data/ingredients.json не найден')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка при загрузке: {str(e)}')
            )
