"""Сериализаторы для моделей проекта."""

from rest_framework import serializers

from djoser.serializers import UserCreateSerializer, UserSerializer
from drf_extra_fields.fields import Base64ImageField

from recipes.models import (Favorite, Follow, Ingredient, Recipe,
                            RecipeIngredient, ShoppingList, Tag, User,
                            MIN_COOKING_TIME, MIN_INGREDIENT_AMOUNT)


class UserWithSubscriptionSerializer(UserSerializer):
    """Сериализатор пользователя для отображения в рецептах."""

    is_subscribed = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        model = User
        fields = UserSerializer.Meta.fields + ('is_subscribed', 'avatar',)
        read_only_fields = fields

    def get_is_subscribed(self, author):
        """Проверка, подписан ли текущий пользователь на автора."""
        request = self.context.get('request')
        return(
            request is not None
            and not request.user.is_anonymous
            and Follow.objects.filter(
                user=request.user,
                author=author,
            ).exists()
        )


class SubscribedAuthorSerializer(UserWithSubscriptionSerializer):
    """Сериализатор автора в списке подписок с его рецептами."""

    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.IntegerField(
        source='recipes.count',
        read_only=True,
    )

    class Meta(UserWithSubscriptionSerializer.Meta):
        fields = (
                    UserWithSubscriptionSerializer.Meta.fields
                    + ('recipes', 'recipes_count')
                )
        read_only_fields = fields

    def get_recipes(self, author):
        """Получает рецепты автора с учетом параметра recipes_limit."""
        from api.serializers import ShortRecipeSerializer

        request = self.context.get('request')
        recipes_limit = None
        if request:
            recipes_limit = request.query_params.get('recipes_limit')
        queryset = author.recipes.all()
        if recipes_limit:
            try:
                queryset = queryset[:int(recipes_limit)]
            except ValueError:
                pass
        return ShortRecipeSerializer(queryset, many=True).data


class AvatarSerializer(serializers.Serializer):
    """Сериализатор для установки аватара."""

    avatar = Base64ImageField(required=True)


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


class IngredientInRecipeSerializer(serializers.ModelSerializer):
    """Сериализатор для ингредиентов, вложенных в рецепт."""

    id = serializers.IntegerField(source='ingredient.id')
    name = serializers.CharField(
        source='ingredient.name', read_only=True
    )
    measurement_unit = serializers.CharField(
        source='ingredient.measurement_unit', read_only=True
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')
        read_only_fields = fields


class RecipeReadSerializer(serializers.ModelSerializer):
    """Сериализатор для чтения рецептов."""

    tags = TagSerializer(many=True, read_only=True)
    author = UserWithSubscriptionSerializer(read_only=True)
    ingredients = IngredientInRecipeSerializer(
        source='recipe_ingredients',
        many=True,
        read_only=True,
    )
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()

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
        read_only_fields = fields

    def _is_in_user_collection(self, recipe, collection):
        """Проверяет, есть ли рецепт в коллекции пользователя."""
        request = self.context.get('request')
        return bool(
            request is not None
            and not request.user.is_anonymous
            and getattr(recipe, collection).filter(
                user=request.user
            ).exists()
        )

    def get_is_favorited(self, recipe):
        """Проверяет, находится ли рецепт в избранном."""
        return self._is_in_user_collection(recipe, 'favorites')

    def get_is_in_shopping_cart(self, recipe):
        """Проверяет, находится ли рецепт в списке покупок."""
        return self._is_in_user_collection(recipe, 'purchases')


class IngredientInRecipeWriteSerializer(serializers.Serializer):
    """Сериализатор ингредиента при создании рецепта."""

    id = serializers.PrimaryKeyRelatedField(
        queryset=Ingredient.objects.all(),
    )
    amount = serializers.IntegerField(min_value=MIN_INGREDIENT_AMOUNT,)

    # def validate(self, data):
    #     """Проверяет отсутствие дубликатов ингредиентов."""
    #     ingredients = data.get('ingredients', [])
    #     ids = [item['id'].id for item in ingredients]
    #     if len(ids) != len(set(ids)):
    #         raise serializers.ValidationError(
    #             'Ингредиенты не должны повторяться')
    #     return data


class RecipeCreateUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления рецепта."""

    ingredients = IngredientInRecipeWriteSerializer(
        many=True,
        write_only=True,
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
    )
    image = Base64ImageField(required=True, allow_null=True)
    cooking_time = serializers.IntegerField(min_value=MIN_COOKING_TIME,)

    class Meta:
        model = Recipe
        fields = (
            'id',
            'tags',
            'author',
            'ingredients',
            'name',
            'image',
            'text',
            'cooking_time',
        )
        read_only_fields = ('author',)

    def to_representation(self, instance):
        """Представляет сохранённый объект через RecipeReadSerializer."""
        return RecipeReadSerializer(
            instance, context=self.context
        ).data

    def _check_duplicates(self, items, get_id, get_name, field_name, label):
        """Проверяет список элементов на дубликаты."""
        ids = [get_id(item) for item in items]
        if len(ids) == len(set(ids)):
            return
        seen = set()
        duplicates = set()
        for item in items:
            item_id = get_id(item)
            if item_id in seen:
                duplicates.add(get_name(item))
            seen.add(item_id)
        raise serializers.ValidationError(
            {field_name: (
                f'{label} не должны повторяться: '
                f'{", ".join(sorted(duplicates))}'
            )}
        )

    def validate(self, recipe_data):
        """Валидация данных рецепта."""
        tags = recipe_data.get('tags')
        if not tags:
            raise serializers.ValidationError(
                {'tags': 'Добавьте хотя бы один тег'}
            )

        ingredients = recipe_data.get('ingredients')
        if not ingredients:
            raise serializers.ValidationError(
                {'ingredients': 'Добавьте хотя бы один ингредиент'}
            )

        self._check_duplicates(
            tags,
            get_id=lambda tag: tag.id,
            get_name=lambda tag: tag.name,
            field_name='tags',
            label='Теги',
        )

        self._check_duplicates(
            ingredients,
            get_id=lambda item: item['id'].id,
            get_name=lambda item: item['id'].name,
            field_name='ingredients',
            label='Ингредиенты',
        )

        # Проверка дубликатов тегов
        # tag_ids = [tag.id for tag in tags]
        # if len(tag_ids) != len(set(tag_ids)):
        #     raise serializers.ValidationError(
        #         {'tags': 'Теги не должны повторяться'}
        #     )

        # tag_ids = [tag.id for tag in tags]
        # if len(tag_ids) != len(set(tag_ids)):
        #     seen = set()
        #     duplicates = set()
        #     for tag in tags:
        #         if tag.id in seen:
        #             duplicates.add(tag.name)
        #         seen.add(tag.id)
        #     raise serializers.ValidationError(
        #         {'tags': (
        #             'Теги не должны повторяться: '
        #             f'{", ".join(sorted(duplicates))}'
        #         )}
        #     )

        # Проверка дубликатов ингредиентов
        # ingredient_ids = [item['id'].id for item in ingredients]
        # if len(ingredient_ids) != len(set(ingredient_ids)):
        #     raise serializers.ValidationError(
        #         {'ingredients': ('Ингредиенты не должны повторяться')}
        #     )

        # ingredient_ids = [item['id'].id for item in ingredients]
        # if len(ingredient_ids) != len(set(ingredient_ids)):
        #     seen = set()
        #     duplicates = set()
        #     for item in ingredients:
        #         if item['id'].id in seen:
        #             duplicates.add(item['id'].name)
        #         seen.add(item['id'].id)
        #     raise serializers.ValidationError(
        #         {'ingredients': (
        #             'Ингредиенты не должны повторяться: '
        #             f'{", ".join(sorted(duplicates))}'
        #         )}
        #     )

        return recipe_data

    def create_ingredients(self, recipe, ingredients_data):
        """Создает связи рецепт-ингредиент."""
        recipe_ingredients = [
            RecipeIngredient(
                recipe=recipe,
                ingredient=item['id'],
                amount=item['amount'],
            )
            for item in ingredients_data
        ]
        RecipeIngredient.objects.bulk_create(recipe_ingredients)

    def create(self, validated_data):
        """Создаёт рецепт с ингредиентами и тегами."""
        ingredients_data = validated_data.pop('ingredients')
        # tags = validated_data.pop('tags')
        # recipe = Recipe.objects.create(**validated_data)
        recipe = super().create(validated_data)
        # recipe.tags.set(tags)
        self.create_ingredients(recipe, ingredients_data)
        return recipe

    def update(self, instance, validated_data):
        """Обновляет рецепт, его теги и ингредиенты."""
        ingredients_data = validated_data.pop('ingredients', None)
        # tags = validated_data.pop('tags', None)
        recipe = super().update(instance, validated_data)

        # for attr, value in validated_data.items():
        #     setattr(instance, attr, value)
        # instance.save()

        # if tags:
        #     instance.tags.set(tags)

        if ingredients_data:
            instance.recipe_ingredients.all().delete()
            self.create_ingredients(instance, ingredients_data)

        return recipe


class ShortRecipeSerializer(serializers.ModelSerializer):
    """Краткий сериализатор рецепта.

    Используется в подписках, избранном и списке покупок.
    """

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')
        read_only_fields = fields
