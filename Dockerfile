FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends nginx && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
RUN SECRET_KEY=build-test-only-not-production DEBUG=0 ALLOWED_HOSTS=testserver python manage.py test core test_links --noinput
COPY --from=frontend /build/dist/ /var/www/timoji/
COPY deploy/nginx.conf /etc/nginx/sites-enabled/default
COPY deploy/start.sh /usr/local/bin/timoji-start
RUN chmod +x /usr/local/bin/timoji-start && mkdir -p /app/media /app/staticfiles
EXPOSE 8080
CMD ["/usr/local/bin/timoji-start"]
