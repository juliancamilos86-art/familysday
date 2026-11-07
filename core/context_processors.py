from django.conf import settings

from .models import ConfiguracionSitio


def site_settings(request):
    """
    Variables globales para todas las plantillas: la configuracion editable del
    admin (config) y los datos del negocio definidos en settings.py.
    """
    try:
        config = ConfiguracionSitio.objects.first()
    except Exception:
        config = None  # por ejemplo, antes de aplicar migraciones
    return {
        "config": config,
        "site_name": settings.SITE_NAME,
        "site_address": settings.SITE_ADDRESS,
        "site_whatsapp_number": settings.SITE_WHATSAPP_NUMBER,
        "site_whatsapp_message": settings.SITE_WHATSAPP_MESSAGE,
        "site_facebook_url": settings.SITE_FACEBOOK_URL,
        "site_tiktok_url": settings.SITE_TIKTOK_URL,
    }
