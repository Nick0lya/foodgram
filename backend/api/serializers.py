"""Сериализаторы для моделей проекта."""

from rest_framework import serializers

from djoser.serializers import UserCreateSerializer, UserSerializer
from drf_extra_fields.fields import Base64ImageField
# from users.fields import Base64ImageField
# from backend.users.serializers import CustomUserSerializer
# from .fields import Base64ImageField

from recipes.models import (Favorite, Follow, Ingredient, Recipe,
                            RecipeIngredient, ShoppingList, Tag, User,)


# class CustomUserCreateSerializer(UserCreateSerializer):
#     """Сериализатор для создания пользователя."""

#     class Meta(UserCreateSerializer.Meta):
#         model = User
#         fields = ('id', 'email', 'username', 'first_name', 'last_name',
#             'password',)


# class CustomUserSerializer(UserSerializer):
#     """Сериализатор для получения данных пользователя."""

#     avatar = serializers.ImageField(required=False, allow_null=True)
#     is_subscribed = serializers.SerializerMethodField()

#     class Meta:
#         model = User
#         fields = (
#             'email',
#             'id',
#             'username',
#             'first_name',
#             'last_name',
#             'is_subscribed',
#             'avatar',
#         )

    # def get_is_subscribed(self, obj):
    #     """Проверяет подписку текущего пользователя на данного автора."""
    #     request = self.context.get('request')
    #     if not request or request.user.is_anonymous:
    #         return False
    #     return Follow.objects.filter(
    #         user=request.user, author=obj
    #     ).exists()


class UserWithSubscriptionSerializer(UserSerializer):
    """Сериализатор пользователя для отображения в рецептах."""

    is_subscribed = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        model = User
        # fields = ('email', 'id', 'username', 'first_name', 'last_name',
            # 'is_subscribed', 'avatar',)
        fields = UserSerializer.Meta.fields + ('is_subscribed', 'avatar',)
        read_only_fields = fields

    def get_is_subscribed(self, author):
        """Проверка, подписан ли текущий пользователь на автора."""
        request = self.context.get('request')
        # if not request or request.user.is_anonymous:
        #     return False
        # return Follow.objects.filter(
        #     user=request.user,
        #     author=author,
        # ).exists()
        return(
            request is not None
            and not request.user.is_anonymous
            and Follow.objects.filter(
                user=request.user,
                author=author,
            ).exists()
        )


# class SubscribeSerializer(serializers.ModelSerializer):
#     """Сериализатор для отображения подписок с рецептами автора."""

#     recipes = serializers.SerializerMethodField()
#     recipes_count = serializers.SerializerMethodField()
#     is_subscribed = serializers.SerializerMethodField()

#     class Meta:
#         model = User
#         fields = (
#             'email',
#             'id',
#             'username',
#             'first_name',
#             'last_name',
#             'is_subscribed',
#             'recipes',
#             'recipes_count',
#             'avatar',
#         )

#     def get_is_subscribed(self, obj):
#         """В списке подписок всегда возвращает True."""
#         return True

#     def get_recipes(self, obj):
#         """Получает рецепты автора с учётом параметра recipes_limit."""
#         # from recipes.serializers import ShortRecipeSerializer
#         from api.serializers import ShortRecipeSerializer

#         request = self.context.get('request')
#         recipes_limit = None
#         if request:
#             recipes_limit = request.query_params.get('recipes_limit')
#         queryset = obj.recipes.all()
#         if recipes_limit:
#             try:
#                 queryset = queryset[:int(recipes_limit)]
#             except ValueError:
#                 pass
#         return ShortRecipeSerializer(queryset, many=True).data

#     def get_recipes_count(self, obj):
#         """Возвращает количество рецептов автора."""
#         return obj.recipes.count()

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


# class RecipeIngredientSerializer(serializers.ModelSerializer):
class IngredientInRecipeSerializer(serializers.ModelSerializer):
    """Сериализатор для ингредиентов, вложенных в рецепт."""

    id = serializers.IntegerField(source='ingredient.id')
    name = serializers.CharField(
        source='ingredient.name', read_only=True
    )
    measurement_unit = serializers.CharField(
        source='ingredient.measurement_unit', read_only=True
    )
    # amount = serializers.DecimalField(
    #     max_digits=10,
    #     decimal_places=2,
    #     coerce_to_string=False,
    # )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')
        read_only_fields = fields


class RecipeReadSerializer(serializers.ModelSerializer):
    """Сериализатор для чтения рецептов."""

    tags = TagSerializer(many=True, read_only=True)
    author = UserWithSubscriptionSerializer(read_only=True)
    # ingredients = serializers.SerializerMethodField()
    ingredients = IngredientInRecipeSerializer(
        source='recipe_ingredients',
        many=True,
        read_only=True,
    )
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()
    # image = Base64ImageField(required=True, allow_null=True)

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

    # def get_ingredients(self, recipe):
    #     """Возвращает список ингредиентов рецепта."""
    #     recipe_ingredients = recipe.recipe_ingredients.select_related(
    #         'ingredient'
    #     )
    #     return IngredientInRecipeSerializer(
    #         recipe_ingredients, many=True
    #     ).data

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
        # request = self.context.get('request')
        # if not request or request.user.is_anonymous:
        #     return False
        # return recipe.favorites.filter(user=request.user).exists()
        return self._is_in_user_collection(recipe, 'favorites')

    def get_is_in_shopping_cart(self, recipe):
        """Проверяет, находится ли рецепт в списке покупок."""
        # request = self.context.get('request')
        # if not request or request.user.is_anonymous:
        #     return False
        # return recipe.purchases.filter(user=request.user).exists()
        return self._is_in_user_collection(recipe, 'purchases')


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
