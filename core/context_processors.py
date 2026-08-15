from django.conf import settings


def site_settings(request):
    """
    Hace disponibles en cualquier plantilla, sin pasarlos vista por vista,
    los datos globales del negocio (nombre, whatsapp, redes sociales).
    Uso en templates: {{ site_name }}, {{ whatsapp_url }}, etc.
    """
    whatsapp_message = settings.SITE_WHATSAPP_MESSAGE.replace(" ", "%20")
    return {
        "site_name": settings.SITE_NAME,
        "site_address": settings.SITE_ADDRESS,
        "site_facebook_url": settings.SITE_FACEBOOK_URL,
        "site_tiktok_url": settings.SITE_TIKTOK_URL,
        "whatsapp_url": f"https://wa.me/{settings.SITE_WHATSAPP_NUMBER}?text={whatsapp_message}",
    }
