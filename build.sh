#!/usr/bin/env bash
# Script de build que Render ejecuta antes de arrancar el servicio.
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate
