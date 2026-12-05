"""
Datos globales disponibles en todas las plantillas.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.conf import settings

from catalog.models import Category

from .models import ConfiguracionSitio, MedioPago, PaginaInformativa

LEGAL_SLUGS = ("politica-de-privacidad", "politica-de-cookies", "garantias", "terminos-y-condiciones")


def _tel(numero):
    return "".join(ch for ch in str(numero or "") if ch.isdigit() or ch == "+")


def _bonito(numero):
    """+573203407607 -> 320 340 7607"""
    digitos = "".join(ch for ch in str(numero or "") if ch.isdigit())
    if digitos.startswith("57") and len(digitos) == 12:
        digitos = digitos[2:]
    if len(digitos) == 10:
        return f"{digitos[:3]} {digitos[3:6]} {digitos[6:]}"
    return numero


def site_settings(request):
    try:
        config = ConfiguracionSitio.objects.first()
        paginas = list(PaginaInformativa.objects.filter(activa=True))
        categorias_nav = list(Category.objects.all()[:8])
        medios_pago = list(MedioPago.objects.filter(activo=True))
    except Exception:  # base de datos sin migrar: el sitio no debe caerse
        config, paginas, categorias_nav, medios_pago = None, [], [], []

    return {
        "config": config,
        "ubicacion": request.session.get("ubicacion"),
        "paginas_legales": [p for p in paginas if p.slug in LEGAL_SLUGS],
        "paginas_footer": paginas,
        "pagina_credito": next((p for p in paginas if p.slug == "compra-a-credito"), None),
        "nav_categories": categorias_nav,
        "medios_pago": medios_pago,
        "site_url": settings.SITE_URL,
        "site_name": settings.SITE_NAME,
        "site_short_name": settings.SITE_SHORT_NAME,
        "site_tagline": settings.SITE_TAGLINE,
        "site_address": settings.SITE_ADDRESS,
        "site_maps_url": settings.SITE_MAPS_URL,
        "site_phone": _tel(settings.SITE_PHONE),
        "site_phone_display": _bonito(settings.SITE_PHONE),
        "site_phone_2": _tel(settings.SITE_PHONE_2),
        "site_phone_2_display": _bonito(settings.SITE_PHONE_2),
        "site_email": (config.empresa_email if config and config.empresa_email else settings.SITE_EMAIL),
        "site_whatsapp_number": settings.SITE_WHATSAPP_NUMBER,
        "site_whatsapp_message": settings.SITE_WHATSAPP_MESSAGE,
        "site_facebook_url": settings.SITE_FACEBOOK_URL,
        "site_instagram_url": settings.SITE_INSTAGRAM_URL,
        "site_tiktok_url": settings.SITE_TIKTOK_URL,
    }
