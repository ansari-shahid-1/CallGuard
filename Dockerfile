FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    CALLGUARD_DATABASE_PATH=/var/lib/callguard/callguard.sqlite3

COPY pyproject.toml README.md requirements.lock ./
COPY src ./src

RUN pip install --no-cache-dir --no-deps -r requirements.lock \
    && pip install --no-cache-dir --no-build-isolation --no-deps .

EXPOSE 8000
VOLUME ["/var/lib/callguard"]

CMD ["uvicorn", "callguard.api.app:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
