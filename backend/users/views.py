from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from djoser.views import UserViewSet

from recipes.models import Follow
from recipes.pagination import CustomPagination
from .models import User
from .serializers import AvatarSerializer, SubscribeSerializer


class CustomUserViewSet(UserViewSet):
    """Кастомный вьюсет для пользователей с подписками."""

    pagination_class = CustomPagination

    def get_queryset(self):
        """Возвращает всех пользователей."""
        return User.objects.all()

    def get_permissions(self):
        """
        Разрешения для разных действий:
        - Регистрация (create) — доступны всем
        - Список (list) — доступны всем
        - Просмотр профиля (retrieve) — доступны всем
        - Остальные действия — только аутентифицированным пользователям
        """

        if self.action in ('list', 'retrieve', 'create'):
            return (AllowAny(),)
        return (IsAuthenticated(),)

    @action(
        detail=False,
        methods=('PUT', 'DELETE'),
        permission_classes=(IsAuthenticated,),
        url_path='me/avatar'
    )
    def avatar(self, request):
        """Установка и удаление аватара текущего пользователя."""
        if request.method == 'PUT':
            serializer = AvatarSerializer(
                data=request.data,
                context={'request': request}
            )
            serializer.is_valid(raise_exception=True)

            # Удаляем старый файл аватара, если он существовал
            if request.user.avatar:
                request.user.avatar.delete(save=False)

            request.user.avatar = serializer.validated_data['avatar']
            request.user.save()

            return Response(
                {'avatar': request.user.avatar.url},
                status=status.HTTP_200_OK
            )

        elif request.method == 'DELETE':
            if request.user.avatar:
                request.user.avatar.delete(save=False)
                request.user.avatar = None
                request.user.save()

            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=('POST', 'DELETE'),
        permission_classes=(IsAuthenticated,)
    )
    def subscribe(self, request, **kwargs):
        """Подписка на автора и отписка."""
        author_id = kwargs.get('pk') or kwargs.get('id')
        author = get_object_or_404(User, pk=author_id)

        if request.method == 'POST':
            if author == request.user:
                return Response(
                    {'errors': 'Нельзя подписаться на самого себя'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            subscribe, created = Follow.objects.get_or_create(
                user=request.user,
                author=author
            )

            if not created:
                return Response(
                    {'errors': 'Вы уже подписаны на этого автора'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            serializer = SubscribeSerializer(
                author,
                context={'request': request}
            )
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        elif request.method == 'DELETE':
            subscribe = Follow.objects.filter(
                user=request.user,
                author=author
            ).first()

            if not subscribe:
                return Response(
                    {'errors': 'Вы не подписаны на этого автора'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            subscribe.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=('GET',),
        permission_classes=(IsAuthenticated,)
    )
    def subscriptions(self, request):
        """Список подписок текущего пользователя."""
        follows = Follow.objects.filter(
            user=request.user
        ).select_related('author')

        authors = [follow.author for follow in follows]

        # Используем пагинатор, настроенный во ViewSet
        page = self.paginate_queryset(authors)

        serializer = SubscribeSerializer(
            page,
            many=True,
            context={'request': request}
        )
        return self.get_paginated_response(serializer.data)
