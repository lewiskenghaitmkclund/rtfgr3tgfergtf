# language: Dockerfile, file: Dockerfile, target: Railway
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash curl ca-certificates git \
    nodejs npm \
    ruby ruby-dev ruby-bundler \
    php-cli composer \
    golang-go \
    lua5.4 luarocks \
    default-jre-headless maven \
    build-essential \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Railway injects PORT; default 5000 for local
ENV PORT=5000
EXPOSE 5000

# One worker: running scripts are tracked in memory.
CMD ["sh", "-c", "exec gunicorn app:app --timeout 120 --workers 1 --threads 16 --bind 0.0.0.0:${PORT}"]