"""Кастомные поля сериализаторов для приложения users.

Содержит поле Base64ImageField для приёма изображений в формате
data URI (base64) вместо обычного multipart/form-data.
"""

import base64
import binascii
import uuid

from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    """Поле для приёма изображений в формате data URI (base64).

    Принимает строку вида ``data:image/<тип>;base64,<данные>``,
    декодирует её и сохраняет как обычный файл с уникальным именем.
    """

    def to_internal_value(self, data):
        """Декодирует base64-строку в ContentFile."""
        if isinstance(data, str) and data.startswith('data:image'):
            try:
                header, imgstr = data.split(';base64,', 1)
            except ValueError:
                raise serializers.ValidationError(
                    'Ожидается формат data:image/<тип>;base64,<данные>'
                )
            ext = header.split('/')[-1].split('+')[0] or 'png'
            try:
                decoded = base64.b64decode(
                    ''.join(imgstr.split()), validate=True
                )
            except (binascii.Error, ValueError):
                raise serializers.ValidationError(
                    'Некорректные base64-данные изображения'
                )
            data = ContentFile(
                decoded, name=f'{uuid.uuid4().hex}.{ext}'
            )
        return super().to_internal_value(data)
