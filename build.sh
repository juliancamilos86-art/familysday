#!/usr/bin/env bash
# Build de Render: instala dependencias, recoge estaticos, migra y siembra el contenido base.
# Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_tienda
