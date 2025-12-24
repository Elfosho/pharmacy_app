FROM python:3.11-slim

WORKDIR /app

# Устанавливаем базовые зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Копируем и устанавливаем зависимости
COPY fastapi_app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем приложение
COPY fastapi_app /app
COPY server/data /app/server/data
COPY server/data /app/server/seed
COPY public /app/public

# Создаем папки
RUN mkdir -p /app/data/uploads /app/public/uploads && \
    chmod 755 /app/data/uploads /app/public/uploads

# Устанавливаем переменные окружения
ENV PORT=8000
ENV PYTHONPATH=/app

# Запускаем приложение напрямую
CMD ["python", "run.py"]

