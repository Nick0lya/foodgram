from rest_framework import serializers
from .models import (Favorite, Ingredient, Recipe, RecipeIngredient,
                     ShoppingList, Tag)
from users.fields import Base64ImageField
from users.serializers import CustomUserSerializer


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
    """Сериализатор для ингредиентов в рецепте."""

    id = serializers.IntegerField(source='ingredient.id')
    name = serializers.CharField(source='ingredient.name', read_only=True)
    measurement_unit = serializers.CharField(
        source='ingredient.measurement_unit',
        read_only=True
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=False  # возвращает число, а не строку
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')


class RecipeSerializer(serializers.ModelSerializer):
    """Сериализатор для рецептов."""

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
            'cooking_time'
        )

    def get_ingredients(self, obj):
        """Получение ингредиентов рецепта."""
        recipe_ingredients = obj.recipe_ingredients.select_related(
            'ingredient')
        return RecipeIngredientSerializer(recipe_ingredients, many=True).data

    def get_is_favorited(self, obj):
        """Проверка, находится ли рецепт в избранном."""
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return False
        # return Favorite.objects.filter(user=request.user, recipe=obj).exists()
        return obj.favorites.filter(user=request.user).exists()

    def get_is_in_shopping_cart(self, obj):
        """Проверка, находится ли рецепт в списке покупок."""
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return False
        # return ShoppingList.objects.filter(user=request.user, recipe=obj).exists()
        return obj.shopping_list.filter(user=request.user).exists()


class RecipeCreateUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления рецепта."""

    ingredients = serializers.ListField(
        child=serializers.DictField(),
        write_only=True
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True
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
            'cooking_time'
        )

    def _validate_ingredients(self, ingredients_data):
        """
        Проверка корректности списка ингредиентов:
        - Каждый элемент должен содержать 'id' и 'amount'
        - amount должно быть положительным числом
        - Все id должны существовать в БД
        - Не должно быть дубликатов
        """
        if not ingredients_data:
            raise serializers.ValidationError(
                'Добавьте хотя бы один ингредиент'
            )

        # Проверка формата и сбор id
        ingredient_ids = []
        for item in ingredients_data:
            # Проверка наличия обязательных ключей
            if 'id' not in item or 'amount' not in item:
                raise serializers.ValidationError(
                    'Каждый ингредиент должен содержать поля id и amount'
                )

            ingredient_id = item['id']
            amount = item['amount']

            # Проверка типа и значения amount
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

        # Проверка на дубликаты
        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise serializers.ValidationError(
                'Ингредиенты не должны повторяться'
            )

        # Проверка существования всех ингредиентов в БД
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

    # def validate(self, data):
    #     """Валидация данных рецепта."""
    #     ingredients = data.get('ingredients')
    #     tags = data.get('tags')

    #     # if not ingredients:
    #     #     raise serializers.ValidationError(
    #     #         {'ingredients': 'Добавьте хотя бы один ингредиент'}
    #     #     )

    #     # Валидация тегов
    #     if not tags:
    #         raise serializers.ValidationError(
    #             {'tags': 'Добавьте хотя бы один тег'}
    #         )

    #     # Проверка уникальности тегов
    #     tag_ids = [tag.id for tag in tags]
    #     if len(tag_ids) != len(set(tag_ids)):
    #         raise serializers.ValidationError(
    #             {'tags': 'Теги не должны повторяться'}
    #         )

    #     # Валидация ингредиентов
    #     data['ingredients'] = self._validate_ingredients(ingredients)

    #     # # Проверка на дубликаты ингредиентов
    #     # ingredient_ids = [item['id'] for item in ingredients]
    #     # if len(ingredient_ids) != len(set(ingredient_ids)):
    #     #     raise serializers.ValidationError(
    #     #         {'ingredients': 'Ингредиенты не должны повторяться'}
    #     #     )

    #     return data

    # def validate(self, data):
    #     """Валидация с учётом частичного обновления (PATCH)."""
    #     tags = data.get('tags')
    #     if tags is not None:
    #         if not tags:
    #             raise serializers.ValidationError(
    #                 {'tags': 'Добавьте хотя бы один тег'}
    #             )
    #         tag_ids = [tag.id for tag in tags]
    #         if len(tag_ids) != len(set(tag_ids)):
    #             raise serializers.ValidationError(
    #                 {'tags': 'Теги не должны повторяться'}
    #             )

    #     ingredients = data.get('ingredients')
    #     if ingredients is not None:
    #         data['ingredients'] = self._validate_ingredients(ingredients)

    #     return data

    def validate(self, data):
        """Валидация данных рецепта (обязательные поля — и для PUT, и для PATCH)."""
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
        """Создание связей рецепт-ингредиент."""
        recipe_ingredients = [
            RecipeIngredient(
                recipe=recipe,
                ingredient_id=item['id'],
                amount=item['amount']
            )
            for item in ingredients_data
        ]
        RecipeIngredient.objects.bulk_create(recipe_ingredients)

    def create(self, validated_data):
        """Создание рецепта."""
        ingredients_data = validated_data.pop('ingredients')
        tags = validated_data.pop('tags')
        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags)
        self.create_ingredients(recipe, ingredients_data)
        return recipe

    def update(self, instance, validated_data):
        """Обновление рецепта."""
        ingredients_data = validated_data.pop('ingredients', None)
        tags = validated_data.pop('tags', None)

        # Обновление основных полей
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Обновление тегов
        # if tags is not None:
        if tags:
            instance.tags.set(tags)

        # Обновление ингредиентов
        # if ingredients_data is not None:
        if ingredients_data:
            # Удаляем старые ингредиенты
            instance.recipe_ingredients.all().delete()
            # Создаем новые
            self.create_ingredients(instance, ingredients_data)

        return instance


class ShortRecipeSerializer(serializers.ModelSerializer):
    """
    Краткий сериализатор рецепта.
    Используется в подписках, избранном, списке покупок).
    """

    # ingredients = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')

    # def get_ingredients(self, obj):
    #     """Получение ингредиентов рецепта."""
    #     recipe_ingredients = obj.recipe_ingredients.select_related(
    #         'ingredient'
    #     )
        # return RecipeIngredientSerializer(recipe_ingredients, many=True).data
