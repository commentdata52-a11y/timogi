#!/bin/sh
set -eu
if [ -n "${RENDER_EXTERNAL_HOSTNAME:-}" ]; then
 export ALLOWED_HOSTS="${ALLOWED_HOSTS:-$RENDER_EXTERNAL_HOSTNAME}"
 export PUBLIC_URL="${PUBLIC_URL:-https://$RENDER_EXTERNAL_HOSTNAME}"
 export CSRF_TRUSTED_ORIGINS="${CSRF_TRUSTED_ORIGINS:-https://$RENDER_EXTERNAL_HOSTNAME}"
fi
python manage.py migrate --noinput
python manage.py collectstatic --noinput
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
 python manage.py shell -c 'import os; from django.contrib.auth import get_user_model; U=get_user_model(); n=os.environ["DJANGO_SUPERUSER_USERNAME"]; U.objects.filter(username=n).exists() or U.objects.create_superuser(n, os.getenv("DJANGO_SUPERUSER_EMAIL", ""), os.environ["DJANGO_SUPERUSER_PASSWORD"])'
fi
daphne -b 127.0.0.1 -p 8000 asgi:application &
backend_pid=$!
trap 'kill "$backend_pid" 2>/dev/null || true; nginx -s quit 2>/dev/null || true' TERM INT EXIT
nginx -g 'daemon off;' &
nginx_pid=$!
# The service operator explicitly enables this bounded, idempotent future queue.
if [ "${TIMOJI_EDITORIAL_ENABLED:-0}" = "1" ]; then
 python manage.py schedule_editorial &
 python manage.py send_hello_once &
fi
while kill -0 "$backend_pid" 2>/dev/null && kill -0 "$nginx_pid" 2>/dev/null; do sleep 2; done
exit 1
