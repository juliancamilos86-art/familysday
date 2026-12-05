"""
Portada, paginas informativas, boletin, ubicacion de envio, mapa del sitio y robots.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Banner, Category, Product, Promotion, attach_promotions
from catalog.views import _categorias_con_resumen

from .models import BannerPromo, ConfiguracionSitio, PaginaInformativa, Suscriptor, TarjetaGuia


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
        {"titulo": "Hechos para durar", "texto": "Estructuras en madera inmunizada y espumas de alta densidad, fabricadas por nosotros.",
         "imagen_url": "", "boton_texto": "Ver colección", "boton_url": catalogo},
        {"titulo": "Paga a cuotas", "texto": "Llévate tu mueble hoy y págalo con Addi o Sistecrédito, sin papeleo.",
         "imagen_url": "", "boton_texto": "Ver muebles", "boton_url": reverse("catalog:product_search")},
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
        {"etiqueta": "Salas", "titulo": "Cómo elegir el sofá ideal para tu espacio", "enlace_texto": "Ver salas →", "enlace_url": catalogo, "imagen_url": ""},
        {"etiqueta": "Alcobas", "titulo": "La cama y el colchón que tu descanso merece", "enlace_texto": "Ver camas →", "enlace_url": catalogo, "imagen_url": ""},
        {"etiqueta": "Comedores", "titulo": "Una mesa para reunir a toda la familia", "enlace_texto": "Ver comedores →", "enlace_url": catalogo, "imagen_url": ""},
    ]


def _destacados(productos):
    """
    Fichas de la fila que sube sobre el banner: primero las marcadas como
    destacadas, luego las que tienen descuento y luego las mas nuevas. Con 4 o mas
    se muestran filas completas de 4 (maximo 8).
    """
    con_foto = [p for p in productos if p.default_color]
    orden = sorted(con_foto, key=lambda p: (not p.destacado, not p.has_discount, -p.created_at.timestamp()))
    n = len(orden)
    if n >= 4:
        orden = orden[: min(8, n - n % 4)]
    return orden, min(4, len(orden))


def _promociones():
    """
    Promociones en curso para la seccion destacada de la portada (maximo 3): porcentaje,
    categorias que cubre, cuanto falta para que terminen y hasta 4 muebles de muestra.
    Todo sale de Catalogo > Promociones en el panel.
    """
    ahora = timezone.now()
    promos = list(
        Promotion.objects.filter(is_active=True, starts_at__lte=ahora, ends_at__gte=ahora)
        .prefetch_related("products", "categories")
        .order_by("ends_at")[:3]
    )
    resultado = []
    for promo in promos:
        ids = [p.id for p in promo.products.all()]
        cats = list(promo.categories.all())
        base = Product.objects.filter(is_active=True).filter(Q(id__in=ids) | Q(category__in=cats)).distinct()
        muestra = [p for p in attach_promotions(base.select_related("category").prefetch_related("colors")[:12]) if p.default_color][:4]
        resultado.append(
            {
                "promo": promo,
                "productos": muestra,
                "total": base.count(),
                "categorias": [c.name for c in cats],
                "url": f"{reverse('catalog:product_search')}?promo={promo.pk}",
            }
        )
    return resultado


def home(request):
    config = ConfiguracionSitio.objects.first()
    productos = attach_promotions(
        Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors")
    )
    offers = [p for p in productos if p.has_discount and p.default_color][:8]
    destacados, destacados_cols = _destacados(productos)

    catalogo = [p for p in sorted(productos, key=lambda p: p.created_at, reverse=True) if p.default_color][:12]
    cats_catalogo = []
    for p in catalogo:
        if p.category not in cats_catalogo:
            cats_catalogo.append(p.category)

    now = timezone.now()
    countdown_promo = (
        Promotion.objects.filter(is_active=True, show_countdown=True, starts_at__lte=now, ends_at__gte=now)
        .order_by("ends_at")
        .first()
    )
    inspiracion = []
    if config:
        inspiracion = [img for img in (config.inspiracion_imagen_1, config.inspiracion_imagen_2, config.inspiracion_imagen_3) if img]

    return render(
        request,
        "core/home.html",
        {
            "banners": Banner.objects.filter(is_active=True),
            "categories": [c for c in _categorias_con_resumen() if c.n or c.portada],
            "offers": offers,
            "destacados": destacados,
            "destacados_cols": destacados_cols,
            "catalogo": catalogo,
            "cats_catalogo": cats_catalogo,
            "countdown_promo": countdown_promo,
            "inspiracion": inspiracion,
            "promociones": _promociones(),
            "promos": _promos(),
            "guias": _guias(),
        },
    )


def _volver(request, defecto="core:home"):
    destino = request.META.get("HTTP_REFERER", "")
    if destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(destino)
    return redirect(defecto)


@require_POST
def newsletter_subscribe(request):
    """Guarda el correo del boletin (con campo trampa anti-spam 'website')."""
    if not request.POST.get("website"):
        email = (request.POST.get("email") or "").strip().lower()
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Escribe un correo válido.")
        else:
            _, created = Suscriptor.objects.get_or_create(email=email)
            if created:
                messages.success(request, "¡Listo! Te avisaremos de nuestras ofertas y nuevos muebles.")
            else:
                messages.info(request, "Ese correo ya está suscrito.")
    return _volver(request)


def pagina(request, slug):
    """Pagina informativa editable (politicas, garantias, entregas...)."""
    pag = get_object_or_404(PaginaInformativa, slug=slug, activa=True)
    parrafos = [p.strip() for p in pag.contenido.replace("\r\n", "\n").split("\n\n") if p.strip()]
    otras = PaginaInformativa.objects.filter(activa=True).exclude(pk=pag.pk)
    return render(request, "core/pagina.html", {"pagina": pag, "parrafos": parrafos, "otras": otras})


def robots_txt(request):
    lineas = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /carrito/",
        "Disallow: /cuenta/",
        "Disallow: /pagos/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lineas) + "\n", content_type="text/plain")


UN_ANIO = 60 * 60 * 24 * 365


def ubicacion(request):
    """Selector de ubicacion de envio (departamento + ciudad), guardado en la sesion."""
    from .colombia import DEPARTAMENTOS

    siguiente = request.POST.get("next") or request.GET.get("next") or ""
    if not url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        siguiente = ""
    actual = request.session.get("ubicacion") or {}

    if request.method == "POST":
        departamento = (request.POST.get("departamento") or "").strip()
        ciudad = (request.POST.get("ciudad") or "").strip()[:60]
        if departamento not in DEPARTAMENTOS or not ciudad:
            messages.error(request, "Elige tu departamento y escribe tu ciudad o municipio.")
            actual = {"departamento": departamento, "ciudad": ciudad}
        else:
            request.session["ubicacion"] = {"departamento": departamento, "ciudad": ciudad}
            if request.POST.get("recordar"):
                request.session.set_expiry(UN_ANIO)
            messages.success(request, f"Ubicación guardada: {ciudad}, {departamento}.")
            return redirect(siguiente or "core:home")

    return render(request, "core/ubicacion.html", {"departamentos": DEPARTAMENTOS, "actual": actual, "next": siguiente})


def mapa_del_sitio(request):
    from catalog.models import Ambiente

    return render(
        request,
        "core/mapa.html",
        {
            "categorias": Category.objects.all(),
            "productos": Product.objects.filter(is_active=True).select_related("category").order_by("category__order", "name")[:400],
            "ambientes": Ambiente.objects.filter(is_active=True),
            "paginas": PaginaInformativa.objects.filter(activa=True),
        },
    )
