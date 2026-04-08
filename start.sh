#!/usr/bin/env bash
set -o errexit
set -o pipefail

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec gunicorn billing_desktop.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --log-file - \
  --access-logfile -
