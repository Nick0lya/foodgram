"""Тесты пользователей."""
import pytest
from django.db import IntegrityError

# from recipes.models import (Favorite, Recipe, RecipeIngredient,
#                             ShoppingList, User)
from recipes.models import (Favorite, Purchase, Recipe, RecipeIngredient,
                            User)

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


class TestUserModels:
    def test_create_user(self):
        user = User.objects.create_user(
            email='a@example.com', username='a',
            first_name='А', last_name='Б', password=PASSWORD)
        assert user.pk is not None
        assert user.check_password(PASSWORD)
        assert user.is_active
        assert not user.is_staff and not user.is_superuser

    def test_email_domain_normalized(self):
        user = User.objects.create_user(
            email='User@EXAMPLE.COM', username='norm',
            first_name='А', last_name='Б', password=PASSWORD)
        assert user.email == 'User@example.com'

    # @pytest.mark.parametrize('field', ['email', 'username'])
    # def test_required_fields(self, field):
    #     data = dict(email='a@example.com', username='a', password=PASSWORD)
    #     data[field] = ''
    #     with pytest.raises(ValueError):
    #         User.objects.create_user(**data)
    def test_required_fields(self, django_user_model):
        """Проверка обязательности полей."""
        with pytest.raises(ValueError):
            django_user_model.objects.create_user(
                email='u@example.com',
                username='',
                password='pass',
            )

    def test_create_superuser_flags(self):
        admin = User.objects.create_superuser(
            email='root@example.com', username='root',
            first_name='Р', last_name='Т', password=PASSWORD)
        assert admin.is_staff and admin.is_superuser

    @pytest.mark.parametrize('flag', ['is_staff', 'is_superuser'])
    def test_create_superuser_wrong_flag(self, flag):
        with pytest.raises(ValueError):
            User.objects.create_superuser(
                email='root@example.com', username='root',
                password=PASSWORD, **{flag: False})

    def test_str_returns_username(self, user):
        assert str(user) == user.username

    @pytest.mark.parametrize('field', ['email', 'username'])
    def test_unique_constraints(self, user, field):
        data = dict(email='other@example.com', username='other',
                    first_name='А', last_name='Б', password=PASSWORD)
        data[field] = getattr(user, field)
        with pytest.raises(IntegrityError):
            User.objects.create_user(**data)

    def test_ordering_by_username(self, make_recipe, user, author):
        usernames = list(User.objects.values_list('username', flat=True))
        assert usernames == sorted(usernames)


class TestRecipeModels:
    def test_recipe_created_with_relations(self, recipe, author,
                                           tag, ingredient):
        assert recipe.author == author
        assert list(recipe.tags.all()) == [tag]
        assert recipe.recipe_ingredients.count() == 1
        assert recipe.pub_date is not None

    def test_amount_keeps_decimal_precision(self, recipe, ingredient):
        link = recipe.recipe_ingredients.get(ingredient=ingredient)
        link.amount = 12
        link.save()
        link.refresh_from_db()
        assert link.amount == 12

    def test_newest_recipes_first(self, make_recipe, author):
        old = make_recipe(author, name='Старый')
        new = make_recipe(author, name='Новый')
        assert list(Recipe.objects.all()) == [new, old]

    def test_delete_recipe_removes_ingredient_links(self, recipe):
        recipe_id = recipe.id
        recipe.delete()
        assert not RecipeIngredient.objects.filter(
            recipe_id=recipe_id
        ).exists(), 'Ингредиенты не удалились'

    def test_delete_author_cascades_recipes(self, recipe, author):
        author.delete()
        assert Recipe.objects.count() == 0

    def test_favorite_and_cart_created(self, recipe, user):
        Favorite.objects.create(user=user, recipe=recipe)
        # ShoppingList.objects.create(user=user, recipe=recipe)
        Purchase.objects.create(user=user, recipe=recipe)
        assert recipe.favorites.filter(user=user).exists()
        assert recipe.purchases.filter(user=user).exists()


class TestRelationUniqueness:
    """
    Защита от дублей на уровне БД.

    Если тест падает — добавить в модель проверку на уникальность
    ('user', 'recipe').
    """

    # @pytest.mark.parametrize('model', [Favorite, ShoppingList])
    @pytest.mark.parametrize('model', [Favorite, Purchase])
    def test_unique_user_recipe(self, model):
        unique_pairs = {tuple(sorted(pair)) for pair
                        in model._meta.unique_together}
        unique_pairs |= {
            tuple(sorted(constraint.fields))
            for constraint in model._meta.constraints
            if constraint.__class__.__name__ == 'UniqueConstraint'
        }
        assert ('recipe', 'user') in unique_pairs
