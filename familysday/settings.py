"""
Configuracion del proyecto Almacen de Muebles Family's Day (Madrid, Cundinamarca).

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05

Todas las claves y datos sensibles se leen de variables de entorno (nunca se
escriben aqui). En local se cargan desde un archivo .env (ver .env.example); en
Render se configuran en Environment > Environment Variables del servicio.
Los datos publicos del negocio (nombre, telefono, redes) traen como valor por
defecto los de Family's Day y se pueden cambiar por variable de entorno.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "si")


def env(name, default=""):
    return os.environ.get(name, default).strip()


# --------------------------------------------------------------------------
# Seguridad
# --------------------------------------------------------------------------
DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = env("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "clave-insegura-solo-para-desarrollo-local"
    else:
        # Falla en el build de Render (collectstatic) y Render conserva la version anterior en linea.
        raise ImproperlyConfigured(
            "Falta DJANGO_SECRET_KEY. Definela en Render (Environment) o en tu .env local."
        )

ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

RENDER_EXTERNAL_HOSTNAME = env("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Un host que empieza con "." (ej: ".onrender.com") se convierte en comodin para CSRF.
CSRF_TRUSTED_ORIGINS = [
    f"https://*{h}" if h.startswith(".") else f"https://{h}"
    for h in ALLOWED_HOSTS
    if h not in ("localhost", "127.0.0.1")
]
for _origin in env("DJANGO_CSRF_TRUSTED_ORIGINS").split(","):
    if _origin.strip():
        CSRF_TRUSTED_ORIGINS.append(_origin.strip())

# --------------------------------------------------------------------------
# Aplicaciones
# --------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django.contrib.humanize",

    # Terceros
    "cloudinary",
    "cloudinary_storage",

    # Apps propias
    "core",
    "catalog",
    "orders",
    "accounts",
    "payments",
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
            # Filtros de precio ({{ x|cop }}) e imagenes ({{ foto|cdn:"w_640" }}) en todas las plantillas.
            "builtins": ["core.templatetags.shop"],
        },
    },
]

WSGI_APPLICATION = "familysday.wsgi.application"

# --------------------------------------------------------------------------
# Base de datos (DATABASE_URL: Neon; sin ella usa SQLite local)
# --------------------------------------------------------------------------
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        conn_health_checks=True,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# Estaticos (whitenoise) y media (Cloudinary cuando hay credenciales)
# --------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

CLOUDINARY_STORAGE = {
    "CLOUD_NAME": env("CLOUDINARY_CLOUD_NAME"),
    "API_KEY": env("CLOUDINARY_API_KEY"),
    "API_SECRET": env("CLOUDINARY_API_SECRET"),
}
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

_USE_CLOUDINARY = bool(env("CLOUDINARY_CLOUD_NAME"))
STORAGES = {
    "default": {
        "BACKEND": (
            "cloudinary_storage.storage.MediaCloudinaryStorage"
            if _USE_CLOUDINARY
            else "django.core.files.storage.FileSystemStorage"
        )
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:home"
LOGOUT_REDIRECT_URL = "core:home"

# --------------------------------------------------------------------------
# Datos publicos del negocio (core.context_processors.site_settings).
# Lo que quede vacio simplemente no se muestra.
# --------------------------------------------------------------------------
SITE_NAME = env("SITE_NAME", "Almacén de Muebles Family's Day")
SITE_SHORT_NAME = env("SITE_SHORT_NAME", "Family's Day")
SITE_TAGLINE = env("SITE_TAGLINE", "Fabricamos los muebles donde tu familia vive sus mejores días.")
SITE_WHATSAPP_NUMBER = env("SITE_WHATSAPP_NUMBER", "573203407607").lstrip("+").replace(" ", "")
SITE_WHATSAPP_MESSAGE = env("SITE_WHATSAPP_MESSAGE", "Hola Family's Day, quiero más información sobre sus muebles")
SITE_PHONE = env("SITE_PHONE", "+573203407607")
SITE_PHONE_2 = env("SITE_PHONE_2", "+573041229100")
SITE_EMAIL = env("SITE_EMAIL")
SITE_FACEBOOK_URL = env("SITE_FACEBOOK_URL", "https://www.facebook.com/100086029354679")
SITE_INSTAGRAM_URL = env("SITE_INSTAGRAM_URL", "https://www.instagram.com/familysdaymadrid")
SITE_TIKTOK_URL = env("SITE_TIKTOK_URL", "https://www.tiktok.com/@familysdaymadrid")
SITE_ADDRESS = env("SITE_ADDRESS", "Cra 21 # 6-65, Barrio Sosiego, Madrid, Cundinamarca")
SITE_MAPS_URL = env(
    "SITE_MAPS_URL",
    "https://www.google.com/maps/search/?api=1&query=Cra+21+%23+6-65+Barrio+Sosiego+Madrid+Cundinamarca",
)

# URL publica del sitio (retornos y avisos de pago, sitemap, enlaces absolutos)
SITE_URL = env("SITE_URL", "https://familysday-madrid.onrender.com").rstrip("/")

# --------------------------------------------------------------------------
# Pasarelas de pago (claves SIEMPRE por variable de entorno)
# --------------------------------------------------------------------------
# Wompi: dashboard.wompi.co > Desarrolladores. Son dos secretos distintos.
WOMPI_PUBLIC_KEY = env("WOMPI_PUBLIC_KEY")
WOMPI_PRIVATE_KEY = env("WOMPI_PRIVATE_KEY")
WOMPI_INTEGRITY_SECRET = env("WOMPI_INTEGRITY_SECRET")
WOMPI_EVENTS_SECRET = env("WOMPI_EVENTS_SECRET")
WOMPI_SANDBOX = env_bool("WOMPI_SANDBOX", True)

# Addi (credito en cuotas): credenciales OAuth que entrega Addi al firmar el convenio.
ADDI_CLIENT_ID = env("ADDI_CLIENT_ID")
ADDI_CLIENT_SECRET = env("ADDI_CLIENT_SECRET")
ADDI_SANDBOX = env_bool("ADDI_SANDBOX", True)
ADDI_ALLY_SLUG = env("ADDI_ALLY_SLUG")  # opcional: consulta de montos permitidos

# Sistecredito (Credinet Pay): llaves del convenio comercial.
SISTECREDITO_API_KEY = env("SISTECREDITO_API_KEY")          # Ocp-Apim-Subscription-Key
SISTECREDITO_APP_KEY = env("SISTECREDITO_APP_KEY")          # ApplicationKey
SISTECREDITO_APP_TOKEN = env("SISTECREDITO_APP_TOKEN")      # ApplicationToken
SISTECREDITO_SANDBOX = env_bool("SISTECREDITO_SANDBOX", True)
SISTECREDITO_BASE_URL = env("SISTECREDITO_BASE_URL", "https://api.credinet.co/pay").rstrip("/")

# Tiempo maximo de espera al llamar una pasarela (segundos)
PAYMENTS_TIMEOUT = int(env("PAYMENTS_TIMEOUT", "15") or 15)

# --------------------------------------------------------------------------
# Seguridad adicional en produccion
# --------------------------------------------------------------------------
if not DEBUG:
    # Render termina el HTTPS en su proxy: sin esta linea hay bucle de redirecciones.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 7
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "orders": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "payments": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
