from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Banner, Category, Product, Promotion

from .models import BannerPromo, ConfiguracionSitio, Suscriptor, TarjetaGuia


def _promos():
    """Banners promocionales editables; si no hay ninguno, se usan 2 por defecto."""
    items = list(BannerPromo.objects.filter(activo=True)[:2])
    if items:
        return [
            {
                "titulo": b.titulo,
                "texto": b.texto,
                "imagen_url": b.imagen.url if b.imagen else "",
                "boton_texto": b.boton_texto,
                "boton_url": b.boton_url,
            }
            for b in items
        ]
    catalogo = reverse("catalog:category_list")
    return [
        {"titulo": "Estrena hogar con estilo", "texto": "Salas y comedores con diseño actual y financiación en cuotas.",
         "imagen_url": "", "boton_texto": "Ver colección", "boton_url": catalogo},
        {"titulo": "Hechos para durar", "texto": "Materiales y acabados elegidos para el uso diario de tu familia.",
         "imagen_url": "", "boton_texto": "Ver colección", "boton_url": catalogo},
    ]


def _guias():
    """Tarjetas de ideas editables; si no hay ninguna, se usan 3 por defecto."""
    items = list(TarjetaGuia.objects.filter(activo=True)[:3])
    if items:
        return [
            {
                "etiqueta": g.etiqueta,
                "titulo": g.titulo,
                "enlace_texto": g.enlace_texto,
                "enlace_url": g.enlace_url,
                "imagen_url": g.imagen.url if g.imagen else "",
            }
            for g in items
        ]
    catalogo = reverse("catalog:category_list")
    return [
        {"etiqueta": "Salas", "titulo": "Arma la sala que imaginas", "enlace_texto": "Ver salas →", "enlace_url": catalogo, "imagen_url": ""},
        {"etiqueta": "Comedores", "titulo": "Reúne a la familia en torno a la mesa", "enlace_texto": "Ver comedores →", "enlace_url": catalogo, "imagen_url": ""},
        {"etiqueta": "Descanso", "titulo": "Camas y colchones para dormir mejor", "enlace_texto": "Ver descanso →", "enlace_url": catalogo, "imagen_url": ""},
    ]


def home(request):
    banners = Banner.objects.filter(is_active=True)
    categories = Category.objects.all()
    config = ConfiguracionSitio.objects.first()

    # Productos con descuento vigente (oferta manual o promocion por fechas)
    productos = list(Product.objects.filter(is_active=True).select_related("category"))
    offers = [p for p in productos if p.has_discount][:8]
    ids_ofertas = {p.id for p in offers}
    nuevos = [p for p in sorted(productos, key=lambda p: p.created_at, reverse=True) if p.id not in ids_ofertas][:8]

    now = timezone.now()
    countdown_promo = (
        Promotion.objects.filter(is_active=True, show_countdown=True, starts_at__lte=now, ends_at__gte=now)
        .order_by("ends_at")
        .first()
    )

    inspiracion = []
    if config:
        inspiracion = [
            img for img in (config.inspiracion_imagen_1, config.inspiracion_imagen_2, config.inspiracion_imagen_3) if img
        ]

    return render(
        request,
        "core/home.html",
        {
            "banners": banners,
            "categories": categories,
            "offers": offers,
            "nuevos": nuevos,
            "config": config,
            "countdown_promo": countdown_promo,
            "inspiracion": inspiracion,
            "promos": _promos(),
            "guias": _guias(),
        },
    )


@require_POST
def newsletter_subscribe(request):
    """Guarda el correo del formulario del pie (con trampa anti-spam 'website')."""
    if not request.POST.get("website"):
        email = (request.POST.get("email") or "").strip().lower()
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Escribe un correo válido.")
        else:
            _, created = Suscriptor.objects.get_or_create(email=email)
            if created:
                messages.success(request, "¡Listo! Te avisaremos de nuestras ofertas.")
            else:
                messages.info(request, "Ese correo ya está suscrito.")

    destino = request.META.get("HTTP_REFERER", "")
    if destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(destino)
    return redirect("core:home")
