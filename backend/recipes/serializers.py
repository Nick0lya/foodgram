"""Сериализаторы для моделей приложения recipes."""

from rest_framework import serializers

from users.fields import Base64ImageField
from users.serializers import CustomUserSerializer

from .models import Ingredient, Recipe, RecipeIngredient, Tag


class TagSerializer(serializers.ModelSerializer):
    """Сериализатор для тегов."""

    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class IngredientSerializer(serializers.ModelSerializer):
    """Сериализатор для ингредиентов."""

    class Meta:
        model = Ingredient
        fields = ('id', 'name', 'measurement_unit')


class RecipeIngredientSerializer(serializers.ModelSerializer):
    """Сериализатор для ингредиентов, вложенных в рецепт."""

    id = serializers.IntegerField(source='ingredient.id')
    name = serializers.CharField(
        source='ingredient.name', read_only=True
    )
    measurement_unit = serializers.CharField(
        source='ingredient.measurement_unit', read_only=True
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=False,
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')


class RecipeSerializer(serializers.ModelSerializer):
    """Сериализатор для чтения рецептов."""

    tags = TagSerializer(many=True, read_only=True)
    author = CustomUserSerializer(read_only=True)
    ingredients = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()
    image = Base64ImageField(required=True, allow_null=True)

    class Meta:
        model = Recipe
        fields = (
            'id',
            'tags',
            'author',
            'ingredients',
            'is_favorited',
            'is_in_shopping_cart',
            'name',
            'image',
            'text',
            'cooking_time',
        )

    def get_ingredients(self, recipe):
        """Возвращает список ингредиентов рецепта."""
        recipe_ingredients = recipe.recipe_ingredients.select_related(
            'ingredient'
        )
        return RecipeIngredientSerializer(
            recipe_ingredients, many=True
        ).data

    def get_is_favorited(self, recipe):
        """Проверяет, находится ли рецепт в избранном."""
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return False
        return recipe.favorites.filter(user=request.user).exists()

    def get_is_in_shopping_cart(self, recipe):
        """Проверяет, находится ли рецепт в списке покупок."""
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return False
        return recipe.shopping_list.filter(user=request.user).exists()


class RecipeCreateUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления рецепта."""

    ingredients = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
    )
    image = Base64ImageField(required=True, allow_null=True)

    class Meta:
        model = Recipe
        fields = (
            'ingredients',
            'tags',
            'image',
            'name',
            'text',
            'cooking_time',
        )

    def _validate_ingredients(self, ingredients_data):
        """Проверяет корректность списка ингредиентов.

        Проверяет:
        - наличие обязательных ключей ``id`` и ``amount``;
        - ``amount`` — положительное число;
        - все ``id`` существуют в БД;
        - нет дубликатов.
        """
        if not ingredients_data:
            raise serializers.ValidationError(
                'Добавьте хотя бы один ингредиент'
            )

        ingredient_ids = []
        for item in ingredients_data:
            if 'id' not in item or 'amount' not in item:
                raise serializers.ValidationError(
                    'Каждый ингредиент должен содержать поля id и amount'
                )

            ingredient_id = item['id']
            amount = item['amount']

            try:
                amount_value = float(amount)
            except (TypeError, ValueError):
                raise serializers.ValidationError(
                    f'Количество для ингредиента {ingredient_id} '
                    f'должно быть числом'
                )

            if amount_value <= 0:
                raise serializers.ValidationError(
                    f'Количество для ингредиента {ingredient_id} '
                    f'должно быть больше 0'
                )

            ingredient_ids.append(ingredient_id)

        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise serializers.ValidationError(
                'Ингредиенты не должны повторяться'
            )

        existing_ids = set(
            Ingredient.objects.filter(id__in=ingredient_ids)
            .values_list('id', flat=True)
        )
        missing_ids = set(ingredient_ids) - existing_ids
        if missing_ids:
            raise serializers.ValidationError(
                f'Ингредиенты с id {sorted(missing_ids)} не найдены'
            )

        return ingredients_data

    def validate(self, data):
        """Валидация данных рецепта."""
        tags = data.get('tags')
        if not tags:
            raise serializers.ValidationError(
                {'tags': 'Добавьте хотя бы один тег'}
            )

        tag_ids = [tag.id for tag in tags]
        if len(tag_ids) != len(set(tag_ids)):
            raise serializers.ValidationError(
                {'tags': 'Теги не должны повторяться'}
            )

        ingredients = data.get('ingredients')
        if not ingredients:
            raise serializers.ValidationError(
                {'ingredients': 'Добавьте хотя бы один ингредиент'}
            )

        data['ingredients'] = self._validate_ingredients(ingredients)
        return data

    def create_ingredients(self, recipe, ingredients_data):
        """Создаёт связи рецепт-ингредиент."""
        recipe_ingredients = [
            RecipeIngredient(
                recipe=recipe,
                ingredient_id=item['id'],
                amount=item['amount'],
            )
            for item in ingredients_data
        ]
        RecipeIngredient.objects.bulk_create(recipe_ingredients)

    def create(self, validated_data):
        """Создаёт рецепт с ингредиентами и тегами."""
        ingredients_data = validated_data.pop('ingredients')
        tags = validated_data.pop('tags')
        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags)
        self.create_ingredients(recipe, ingredients_data)
        return recipe

    def update(self, instance, validated_data):
        """Обновляет рецепт, его теги и ингредиенты."""
        ingredients_data = validated_data.pop('ingredients', None)
        tags = validated_data.pop('tags', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if tags:
            instance.tags.set(tags)

        if ingredients_data:
            instance.recipe_ingredients.all().delete()
            self.create_ingredients(instance, ingredients_data)

        return instance


class ShortRecipeSerializer(serializers.ModelSerializer):
    """Краткий сериализатор рецепта.

    Используется в подписках, избранном и списке покупок.
    """

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')
