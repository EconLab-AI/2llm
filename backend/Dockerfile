FROM python:3.12-slim

# System-Deps für verschiedene Converter und Playwright
RUN apt-get update && apt-get install -y --no-install-recommends \
    poppler-utils \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python Dependencies (minimal package structure for layer caching)
COPY pyproject.toml .
RUN mkdir -p app && touch app/__init__.py
RUN pip install --no-cache-dir .

# Playwright für Crawl4AI
RUN playwright install chromium --with-deps

# App Code (overwrites minimal stub)
COPY . .

# Data Volume
VOLUME ["/app/data"]
ENV MARKITDOWN_DB_PATH=/app/data/data.db

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
