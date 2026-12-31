FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY bot ./bot

RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin bot \
    && mkdir -p /app/data /app/backups \
    && chown -R bot:bot /app/data /app/backups

USER bot

CMD ["python", "main.py"]
