"""Формирование текстового списка покупок."""

from django.template.backends.django import DjangoTemplates
from django.utils import timezone

# Отдельный движок для текстовых отчётов: HTML-экранирование не нужно.
text_engine = DjangoTemplates({
    'NAME': 'text_reports',
    'DIRS': [],
    'APP_DIRS': False,
    'OPTIONS': {'autoescape': False},
})

HEADER = text_engine.from_string(
    'Список покупок от {{ date|date:"d.m.Y" }}'
)
INGREDIENT_LINE = text_engine.from_string(
    '{{ num }}. {{ name|capfirst }} ({{ unit }}) — {{ amount }}'
)
RECIPE_LINE = text_engine.from_string(
    '{{ num }}. «{{ name }}» — {{ author }}'
    '{% if tags %} (теги: {{ tags }}){% endif %}'
)
SEPARATOR = '-' * 40


def build_shopping_list_text(ingredients, recipes):
    """Собирает текст списка покупок из ингредиентов и рецептов."""
    return '\n'.join([
        HEADER.render({'date': timezone.localdate()}),
        SEPARATOR,
        'Продукты:',
        *[
            INGREDIENT_LINE.render({
                'num': num,
                'name': row['ingredient__name'],
                'unit': row['ingredient__measurement_unit'],
                'amount': row['amount'],
            })
            for num, row in enumerate(ingredients, start=1)
        ],
        SEPARATOR,
        'Рецепты:',
        *[
            RECIPE_LINE.render({
                'num': num,
                'name': recipe.name,
                'author': recipe.author.username,
                'tags': ', '.join(
                    tag.name for tag in recipe.tags.all()
                ),
            })
            for num, recipe in enumerate(recipes, start=1)
        ],
        '',
    ])
