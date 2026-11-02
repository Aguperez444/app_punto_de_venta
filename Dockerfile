FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AUTO_MIGRATE=1 \
    API_HOST=0.0.0.0 \
    API_PORT=8000

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
        "sqlalchemy>=2.0.44" \
        "psycopg[binary]>=3.2.10" \
        "alembic>=1.17.0" \
        "fastapi>=0.115.0" \
        "uvicorn>=0.32.0"

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
COPY scripts ./scripts

RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["python", "-m", "app.runners.run_api"]
