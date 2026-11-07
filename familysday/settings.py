"""
Configuracion del proyecto Family's Day Madrid.

Todas las claves y datos sensibles se leen de variables de entorno
(nunca se escriben directamente aqui). En local se cargan desde un
archivo .env (ver .env.example); en Render se configuran como
"Environment Variables" en el dashboard del servicio.
"""

import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# Seguridad
# --------------------------------------------------------------------------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "clave-insegura-solo-para-desarrollo-local")

DEBUG = os.environ.get("DJANGO_DEBUG", "False") == "True"

ALLOWED_HOSTS = os.environ.get(
    "DJANGO_ALLOWED_HOSTS",
    "localhost,127.0.0.1"
).split(",")

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS if h not in ("localhost", "127.0.0.1")]

# --------------------------------------------------------------------------
# Aplicaciones instaladas
# --------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Terceros
    "cloudinary",
    "cloudinary_storage",

    # Apps propias del proyecto (cada una es un modulo MVC independiente)
    "core",
    "catalog",
    "orders",
    "accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "familysday.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Plantillas globales del sitio (base.html, navbar, footer) viven en
        # /templates. Cada app ademas tiene sus propias plantillas en
        # <app>/templates/<app>/ siguiendo la convencion de Django.
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "orders.context_processors.cart_summary",
                "core.context_processors.site_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "familysday.wsgi.application"

# --------------------------------------------------------------------------
# Base de datos
# --------------------------------------------------------------------------
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

# --------------------------------------------------------------------------
# Validacion de contrasenas
# --------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --------------------------------------------------------------------------
# Internacionalizacion
# --------------------------------------------------------------------------
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# Archivos estaticos (CSS, JS) - servidos con whitenoise en produccion
# --------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# --------------------------------------------------------------------------
# Archivos de media (imagenes de productos) -> Cloudinary
# --------------------------------------------------------------------------
CLOUDINARY_STORAGE = {
    "CLOUD_NAME": os.environ.get("CLOUDINARY_CLOUD_NAME"),
    "API_KEY": os.environ.get("CLOUDINARY_API_KEY"),
    "API_SECRET": os.environ.get("CLOUDINARY_API_SECRET"),
}
DEFAULT_FILE_STORAGE = "cloudinary_storage.storage.MediaCloudinaryStorage"
MEDIA_URL = "/media/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:home"
LOGOUT_REDIRECT_URL = "core:home"

# --------------------------------------------------------------------------
# Datos propios del negocio (usados en context_processor core.site_settings)
# --------------------------------------------------------------------------
SITE_NAME = "Almacén de Muebles Family's Day"
SITE_WHATSAPP_NUMBER = os.environ.get("SITE_WHATSAPP_NUMBER", "573203407607")
SITE_WHATSAPP_MESSAGE = "Hola, quiero mas informacion sobre sus muebles"
SITE_FACEBOOK_URL = "https://www.facebook.com/100086029354679"
SITE_TIKTOK_URL = "https://www.tiktok.com/@familysdaymadrid"
SITE_ADDRESS = "Cra 21 # 6-65, Barrio Sosiego, Madrid, Cundinamarca"

# --------------------------------------------------------------------------
# Pasarelas de pago (claves reales SIEMPRE por variable de entorno)
# --------------------------------------------------------------------------
WOMPI_PUBLIC_KEY = os.environ.get("WOMPI_PUBLIC_KEY", "")
WOMPI_PRIVATE_KEY = os.environ.get("WOMPI_PRIVATE_KEY", "")
WOMPI_EVENTS_SECRET = os.environ.get("WOMPI_EVENTS_SECRET", "")
WOMPI_SANDBOX = os.environ.get("WOMPI_SANDBOX", "True") == "True"

SISTECREDITO_API_KEY = os.environ.get("SISTECREDITO_API_KEY", "")
SISTECREDITO_BASE_URL = os.environ.get("SISTECREDITO_BASE_URL", "")

# --------------------------------------------------------------------------
# Seguridad adicional en produccion
# --------------------------------------------------------------------------
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 7
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}

# --------------------------------------------------------------------------
# Pasarelas de Pago (Addi / Sistecrédito)
# --------------------------------------------------------------------------
ADDI_API_KEY = os.environ.get("ADDI_API_KEY", "")
SISTECREDITO_API_KEY = os.environ.get("SISTECREDITO_API_KEY", "")

# URL base del sitio (para callbacks de pago)
SITE_URL = os.environ.get("SITE_URL", "https://familysday-madrid.onrender.com")