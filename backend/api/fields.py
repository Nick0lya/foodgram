"""Кастомные поля для сериализаторов."""
import base64
import binascii
import uuid

from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    """Поле для загрузки изображений в формате base64."""

    default_error_messages = {
        'invalid_image': (
            'Загрузите корректное изображение.'
        ),
    }

    def to_internal_value(self, data):
        if isinstance(data, str) and data.startswith(
            'data:image'
        ):
            try:
                format_, imgstr = data.split(';base64,')
            except ValueError:
                self.fail('invalid_image')
            ext = format_.split('/')[-1]
            try:
                decoded = base64.b64decode(imgstr)
            except (binascii.Error, ValueError, TypeError):
                self.fail('invalid_image')
            # Уникальное имя, чтобы повторная загрузка
            # не совпадала с предыдущим файлом.
            name = f'{uuid.uuid4()}.{ext}'
            data = ContentFile(decoded, name=name)
        return super().to_internal_value(data)
