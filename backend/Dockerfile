FROM python:3.12-slim

WORKDIR /app

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем Poetry
RUN pip install poetry==1.8.3

# Копируем зависимости
COPY pyproject.toml poetry.lock ./

# Устанавливаем зависимости
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --no-root

# Копируем исходный код
COPY src/ ./src/

# ВАЖНО: Добавляем src в PYTHONPATH
ENV PYTHONPATH=/app/src:$PYTHONPATH

EXPOSE 8000

CMD ["uvicorn", "personal_dashboard_ai_orchestra.main:app", "--host", "0.0.0.0", "--port", "8000"]