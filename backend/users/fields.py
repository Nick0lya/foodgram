import base64
import binascii
import uuid

from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    """Поле для приёма изображений в формате data URI (base64)."""

    def to_internal_value(self, data):
        if isinstance(data, str) and data.startswith('data:image'):
            try:
                header, imgstr = data.split(';base64,', 1)
            except ValueError:
                raise serializers.ValidationError(
                    'Ожидается формат data:image/<тип>;base64,<данные>'
                )

            ext = header.split('/')[-1].split('+')[0] or 'png'

            try:
                # убираем возможные переносы строк и проверяем алфавит
                decoded = base64.b64decode(''.join(imgstr.split()), validate=True)
            except (binascii.Error, ValueError):
                raise serializers.ValidationError(
                    'Некорректные base64-данные изображения'
                )

            # уникальное имя вместо temp.png — нет коллизий и перезаписей
            data = ContentFile(decoded, name=f'{uuid.uuid4().hex}.{ext}')

        return super().to_internal_value(data)