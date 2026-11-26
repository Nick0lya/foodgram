from djoser.serializers import UserCreateSerializer, UserSerializer
from rest_framework import serializers
from .models import User


class CustomUserCreateSerializer(UserCreateSerializer):
    """Сериализатор для создания пользователя."""
    
    class Meta(UserCreateSerializer.Meta):
        model = User
        fields = (
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'password',
        )


class CustomUserSerializer(UserSerializer):
    """Сериализатор для получения данных пользователя."""
    
    avatar = serializers.ImageField(required=False, allow_null=True)
    is_subscribed = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = (
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'avatar',
            'is_subscribed',
        )
    
    def get_is_subscribed(self, author):
        """Проверка подписки на пользователя."""
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return False
        # Здесь будет логика проверки подписки
        # from recipes.models import Follow
        # return Follow.objects.filter(user=request.user, author=author).exists()
        return False
