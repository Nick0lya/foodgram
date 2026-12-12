"""Base62, короткие ссылки, management-команды загрузки данных."""
import io
import json
import string

import pytest
from django.core.management import call_command

from recipes.models import Ingredient, Tag, Recipe
# from recipes.utils import encode_base62

ALPHABET = string.digits + string.ascii_letters


def decode_base62(code):
    number = 0
    for char in code:
        number = number * len(ALPHABET) + ALPHABET.index(char)
    return number


# class TestBase62:
#     @pytest.mark.parametrize('number,expected', [
#         (0, '0'), (1, '1'), (9, '9'), (10, 'a'),
#         (61, 'Z'), (62, '10'), (100, '1C'),
#     ])
#     def test_known_values(self, number, expected):
#         assert encode_base62(number) == expected

#     @pytest.mark.parametrize('number', [1, 7, 61, 62, 1000, 123456, 999999])
#     def test_roundtrip(self, number):
#         assert decode_base62(encode_base62(number)) == number

#     def test_codes_are_unique(self):
#         codes = [encode_base62(n) for n in range(1, 500)]
#         assert len(set(codes)) == len(codes)


# @pytest.mark.django_db
# class TestShortLink:
#     def test_response_contract(self, anon_client, recipe):
#         response = anon_client.get(f'/api/recipes/{recipe.id}/get-link/')
#         assert response.status_code == 200
#         assert set(response.data) == {'short-link'}
#         assert '/s/' in response.data['short-link']
#         assert response.data['short-link'].startswith('http')

#     def test_link_is_stable_after_update(self, author_client, recipe):
#         url = f'/api/recipes/{recipe.id}/get-link/'
#         before = author_client.get(url).data['short-link']
#         author_client.patch(
#             f'/api/recipes/{recipe.id}/', {'name': 'Новое имя'}, format='json')
#         assert author_client.get(url).data['short-link'] == before

#     def test_links_differ_for_recipes(self, anon_client, make_recipe, author):
#         first = make_recipe(author, name='Первый')
#         second = make_recipe(author, name='Второй')
#         links = {
#             anon_client.get(
#                 f'/api/recipes/{r.id}/get-link/').data['short-link']
#             for r in (first, second)
#         }
#         assert len(links) == 2

#     def test_missing_recipe(self, anon_client):
#         assert anon_client.get(
#             '/api/recipes/999999/get-link/').status_code == 404


# """Тесты коротких ссылок и команд управления."""
@pytest.mark.django_db
class TestShortLink:
    """Тесты коротких ссылок на рецепты."""

    def test_short_link_returns_correct_url(
        self, user_client, recipe
    ):
        """Эндпоинт возвращает корректную ссылку."""
        response = user_client.get(
            f'/api/recipes/{recipe.id}/get-link/'
        )
        assert response.status_code == 200
        expected = f'http://testserver/s/{recipe.id}/'
        assert response.data['short-link'] == expected

    def test_short_link_redirects_to_recipe(
        self, client, recipe
    ):
        """Короткая ссылка редиректит на страницу рецепта."""
        response = client.get(f'/s/{recipe.id}/')
        assert response.status_code == 302
        assert response.url == f'/recipes/{recipe.id}/'

    def test_short_link_not_found(self, client):
        """Для несуществующего рецепта возвращается 404."""
        response = client.get('/s/99999/')
        assert response.status_code == 404

    def test_link_is_stable_after_update(
        self, author_client, recipe
    ):
        """Ссылка не меняется после обновления рецепта."""
        url_before = author_client.get(
            f'/api/recipes/{recipe.id}/get-link/'
        ).data['short-link']

        author_client.patch(
            f'/api/recipes/{recipe.id}/',
            {'name': 'Новое имя рецепта'},
            format='json',
        )

        url_after = author_client.get(
            f'/api/recipes/{recipe.id}/get-link/'
        ).data['short-link']

        assert url_before == url_after


@pytest.mark.django_db
class TestLoadIngredients:
    def _write(self, tmp_path, data):
        path = tmp_path / 'ingredients.json'
        path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        return str(path)

    def test_load(self, tmp_path):
        path = self._write(tmp_path, [
            {'name': 'Соль', 'measurement_unit': 'г'},
            {'name': 'Вода', 'measurement_unit': 'мл'},
        ])
        out = io.StringIO()
        call_command('load_ingredients', f'--file={path}', stdout=out)
        assert Ingredient.objects.count() == 2
        assert Ingredient.objects.get(name='Соль').measurement_unit == 'г'

    def test_clear_flag(self, tmp_path, ingredient):
        path = self._write(
            tmp_path, [{'name': 'Соль', 'measurement_unit': 'г'}])
        call_command('load_ingredients', f'--file={path}', '--clear',
                     stdout=io.StringIO())
        assert Ingredient.objects.count() == 1
        assert not Ingredient.objects.filter(name=ingredient.name).exists()

    def test_missing_file_reports_error(self, tmp_path):
        out = io.StringIO()
        call_command('load_ingredients',
                     f'--file={tmp_path / "nope.json"}', stdout=out)

        assert 'не найден' in out.getvalue()
        assert Ingredient.objects.count() == 0


@pytest.mark.django_db
class TestLoadTags:
    def _write(self, tmp_path, data):
        path = tmp_path / 'tags.json'
        path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        return str(path)

    def test_load_and_idempotent(self, tmp_path):
        path = self._write(tmp_path, [
            {'name': 'Завтрак', 'slug': 'breakfast'},
            {'name': 'Обед', 'slug': 'lunch'},
        ])
        call_command('load_tags', f'--file={path}', stdout=io.StringIO())
        call_command('load_tags', f'--file={path}', stdout=io.StringIO())
        assert Tag.objects.count() == 2

    def test_updates_name_by_slug(self, tmp_path, tag):
        path = self._write(tmp_path, [{'name': 'Новое имя', 'slug': tag.slug}])
        call_command('load_tags', f'--file={path}', stdout=io.StringIO())
        tag.refresh_from_db()
        assert tag.name == 'Новое имя'
        assert Tag.objects.count() == 1
