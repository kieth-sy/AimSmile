#!/bin/sh
set -eu

python manage.py migrate --noinput

if [ "${SEED_DEMO:-true}" = "true" ]; then
    if python manage.py shell -c \
      "import sys; from accounts.models import User; sys.exit(0 if User.objects.filter(username='admin').exists() else 1)"; then
        :
    else
        python manage.py seed_demo
    fi
fi

exec gunicorn dental_clinic.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers 1 \
  --threads 4 \
  --timeout 120
