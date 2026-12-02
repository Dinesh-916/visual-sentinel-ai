FROM python:3.11-slim-bookworm

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    redis-server \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY . .

ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "redis-server --daemonize yes && celery -A vision_ml_worker.celery_app worker --loglevel=info & exec uvicorn gateway_api.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
