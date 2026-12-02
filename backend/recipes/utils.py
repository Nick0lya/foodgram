"""Утилиты для работы с короткими ссылками.

Содержит функции кодирования ID рецепта в base62
и формирования коротких URL.
"""

import string

# Алфавит base62: цифры + латинские буквы (верхний + нижний регистр)
ALPHABET = string.digits + string.ascii_letters


def encode_base62(number: int) -> str:
    """Кодирует целое число в base62-строку."""
    if number == 0:
        return ALPHABET[0]
    result = []
    base = len(ALPHABET)
    while number > 0:
        number, remainder = divmod(number, base)
        result.append(ALPHABET[remainder])
    return ''.join(reversed(result))


def get_short_link(recipe_id: int, request) -> str:
    """Возвращает полную короткую ссылку на рецепт.

    Формат: ``<scheme>://<host>/s/<short_code>``.
    """
    short_code = encode_base62(recipe_id)
    # build_absolute_uri подставит текущий домен и схему
    return request.build_absolute_uri(f'/s/{short_code}')
