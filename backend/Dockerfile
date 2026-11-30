FROM python:3.12

WORKDIR /app

# Копируем только requirements для кеширования слоёв
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt --no-cache-dir

# Копируем весь код проекта
COPY . .

RUN pip install gunicorn==21.2.0 --no-cache-dir

# Собираем статику (нужно для админки)
# Миграции будут запускаться через entrypoint или вручную

CMD ["gunicorn", "foodgram_project.wsgi:application", "--bind", "0:8000"]