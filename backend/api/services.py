"""Сервисный слой API: формирование текстовых отчётов."""
# Логика перенесена в RecipeViewSet.download_shopping_cart.
# Старый код сохранён для изучения:
#
# from django.db.models import Sum
# from django.template.backends.django import DjangoTemplates
# from django.utils import timezone
#
# from recipes.models import RecipeIngredient
#
# # Отдельный движок для текстовых отчётов: HTML-экранирование не нужно.
# text_engine = DjangoTemplates({
#     'NAME': 'text_reports',
#     'DIRS': [],
#     'APP_DIRS': False,
#     'OPTIONS': {'autoescape': False},
# })
#
# HEADER = text_engine.from_string(
#     'Список покупок от {{ date|date:"d.m.Y" }}'
# )
# INGREDIENT_LINE = text_engine.from_string(
#     '{{ num }}. {{ name|capfirst }} ({{ unit }}) — {{ amount }}'
# )
# RECIPE_LINE = text_engine.from_string(
#     '{{ num }}. «{{ name }}» — {{ author }}'
#     '{% if tags %} (теги: {{ tags }}){% endif %}'
# )
# SEPARATOR = '-' * 40
#
#
# def build_shopping_list_text(user):
#     """Формирует текст списка покупок пользователя."""
#     # items = user.shopping_list.select_related(
#     #     'recipe__author',
#     # ).prefetch_related('recipe__tags')
#     items = user.purchases.select_related(
#         'recipe__author',
#     ).prefetch_related('recipe__tags')
#     recipes = [item.recipe for item in items]
#     ingredients = (
#         RecipeIngredient.objects.filter(recipe__in=recipes)
#         .values('ingredient__name', 'ingredient__measurement_unit')
#         .annotate(amount=Sum('amount'))
#         .order_by('ingredient__name')
#     )
#     return '\n'.join([
#         HEADER.render({'date': timezone.localdate()}),
#         SEPARATOR,
#         'Продукты:',
#         *[
#             INGREDIENT_LINE.render({
#                 'num': num,
#                 'name': row['ingredient__name'],
#                 'unit': row['ingredient__measurement_unit'],
#                 'amount': row['amount'],
#             })
#             for num, row in enumerate(ingredients, start=1)
#         ],
#         SEPARATOR,
#         'Рецепты:',
#         *[
#             RECIPE_LINE.render({
#                 'num': num,
#                 'name': recipe.name,
#                 'author': recipe.author.username,
#                 'tags': ', '.join(
#                     tag.name for tag in recipe.tags.all()
#                 ),
#             })
#             for num, recipe in enumerate(recipes, start=1)
#         ],
#         '',
#     ])
