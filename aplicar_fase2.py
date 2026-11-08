#!/usr/bin/env python3
"""
FAMILYSDAY - FASE 2 (portada completa estilo tienda grande, con textos propios)
Requiere la fase 1 aplicada. Todo es editable desde /admin/.
Si algun fragmento no coincide con tu codigo, NO escribe nada y te dice cual.
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd()
if not (ROOT / "manage.py").exists():
    sys.exit("Ejecuta esto en la carpeta que contiene manage.py")

plan = {}      # ruta relativa -> (texto normalizado con \n, usa_crlf)
errors = []


def load(rel):
    raw = (ROOT / rel).read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), "\r\n" in raw


def current(rel):
    return plan[rel] if rel in plan else load(rel)


def patch(rel, old, new, count=1):
    try:
        text, crlf = current(rel)
    except FileNotFoundError:
        errors.append(f"{rel}: el archivo no existe")
        return
    if old not in text:
        errors.append(f"{rel}: no encontre este fragmento -> {old[:70]!r}")
        return
    plan[rel] = (text.replace(old, new, count), crlf)


def patch_re(rel, pattern, repl):
    try:
        text, crlf = current(rel)
    except FileNotFoundError:
        errors.append(f"{rel}: el archivo no existe")
        return
    new_text, n = re.subn(pattern, repl, text)
    if n == 0:
        errors.append(f"{rel}: el patron no coincidio -> {pattern[:60]!r}")
        return
    plan[rel] = (new_text, crlf)


def patch_between(rel, start, end, new):
    try:
        text, crlf = current(rel)
    except FileNotFoundError:
        errors.append(f"{rel}: el archivo no existe")
        return
    i, j = text.find(start), text.find(end)
    if i == -1 or j == -1 or j < i:
        errors.append(f"{rel}: no encontre los marcadores {start.strip()[:40]!r} / {end.strip()[:40]!r}")
        return
    plan[rel] = (text[:i] + new + text[j:], crlf)


def append(rel, extra):
    try:
        text, crlf = current(rel)
    except FileNotFoundError:
        errors.append(f"{rel}: el archivo no existe")
        return
    plan[rel] = (text.rstrip("\n") + "\n" + extra, crlf)


def replace_file(rel, text):
    p = ROOT / rel
    crlf = p.exists() and b"\r\n" in p.read_bytes()
    plan[rel] = (text, crlf)


# --------------------------------------------------------------------------
# Requisitos / ya aplicado
# --------------------------------------------------------------------------
try:
    if "class TarjetaGuia" in load("core/models.py")[0]:
        sys.exit("La fase 2 ya esta aplicada en core/models.py. No hago nada.")
    if "class Promotion" not in load("catalog/models.py")[0]:
        sys.exit("Falta la fase 1 (promociones). Corre primero aplicar_fase1.py.")
except FileNotFoundError:
    sys.exit("No encuentro core/models.py o catalog/models.py: ¿estas en la carpeta correcta?")

# --------------------------------------------------------------------------
# 1) core/models.py: textos editables + banners, guias y suscriptores
# --------------------------------------------------------------------------
patch(
    "core/models.py",
    '    class Meta:\n        verbose_name = "Configuración del Sitio"\n',
    '''    # --- Frase de confianza (bajo el hero) ---
    stats_texto = models.CharField(
        "Frase de confianza", max_length=160,
        default="Muebles con diseño, garantía y financiación para familias de toda Colombia",
    )

    # --- Seccion de productos nuevos ---
    nuevos_titulo = models.CharField("Titulo de nuevos productos", max_length=100, default="Recién llegados")
    nuevos_subtitulo = models.TextField("Subtitulo de nuevos productos", blank=True, default="Las últimas piezas de nuestro catálogo.")

    # --- Testimonio / comunidad ---
    testimonio_texto = models.TextField(
        "Texto destacado", blank=True,
        default="Cada pieza se elige pensando en tu hogar: diseño actual, buen precio y acompañamiento hasta la entrega.",
    )
    testimonio_autor = models.CharField("Firma del texto destacado", max_length=80, blank=True, default="Family's Day Madrid")
    testimonio_dato = models.CharField(
        "Dato opcional (ej: cantidad de clientes)", max_length=80, blank=True, default="",
    )

    # --- Guias ---
    guias_titulo = models.CharField("Titulo de las guias", max_length=100, default="Ideas para armar tu hogar")

    # --- Datos de la empresa (pie de pagina; se muestran solo si los llenas) ---
    empresa_razon_social = models.CharField("Razon social", max_length=150, blank=True)
    empresa_nit = models.CharField("NIT", max_length=30, blank=True)
    empresa_email = models.EmailField("Correo de contacto", blank=True)

''' + '    class Meta:\n        verbose_name = "Configuración del Sitio"\n',
)

append(
    "core/models.py",
    '''

class BannerPromo(models.Model):
    """Bloque promocional grande del inicio (se muestran los 2 primeros activos)."""

    titulo = models.CharField("Titulo", max_length=120)
    texto = models.CharField("Texto", max_length=220, blank=True)
    imagen = CloudinaryField("Imagen", folder="familysday/promos", blank=True, null=True)
    boton_texto = models.CharField("Texto del boton", max_length=40, default="Ver colección")
    boton_url = models.CharField("Enlace del boton", max_length=200, default="/catalogo/")
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = "Banner promocional"
        verbose_name_plural = "Banners promocionales"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class TarjetaGuia(models.Model):
    """Tarjeta de 'ideas para armar tu hogar' (se muestran las 3 primeras activas)."""

    etiqueta = models.CharField("Etiqueta corta", max_length=40, blank=True)
    titulo = models.CharField("Titulo", max_length=100)
    enlace_texto = models.CharField("Texto del enlace", max_length=40, default="Ver más →")
    enlace_url = models.CharField("Enlace", max_length=200, default="/catalogo/")
    imagen = CloudinaryField("Imagen", folder="familysday/guias", blank=True, null=True)
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activa", default=True)

    class Meta:
        verbose_name = "Tarjeta de guia"
        verbose_name_plural = "Tarjetas de guia"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class Suscriptor(models.Model):
    """Correos recogidos por el formulario de newsletter del pie."""

    email = models.EmailField("Correo", unique=True)
    creado = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = "Suscriptor"
        verbose_name_plural = "Suscriptores"
        ordering = ["-creado"]

    def __str__(self):
        return self.email
''',
)

# --------------------------------------------------------------------------
# 2) core/admin.py
# --------------------------------------------------------------------------
patch(
    "core/admin.py",
    "from .models import ConfiguracionSitio",
    "from .models import BannerPromo, ConfiguracionSitio, Suscriptor, TarjetaGuia",
)
append(
    "core/admin.py",
    '''

@admin.register(BannerPromo)
class BannerPromoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(TarjetaGuia)
class TarjetaGuiaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "etiqueta", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(Suscriptor)
class SuscriptorAdmin(admin.ModelAdmin):
    list_display = ("email", "creado")
    search_fields = ("email",)
    readonly_fields = ("creado",)
''',
)

# --------------------------------------------------------------------------
# 3) URL de newsletter
# --------------------------------------------------------------------------
patch("familysday/urls.py", "from django.urls import include, path\n",
      "from django.urls import include, path\n\nfrom core import views as core_views\n")
patch("familysday/urls.py", '    path("admin/", admin.site.urls),\n',
      '    path("newsletter/", core_views.newsletter_subscribe, name="newsletter_subscribe"),\n'
      '    path("admin/", admin.site.urls),\n')

# --------------------------------------------------------------------------
# 4) core/views.py
# --------------------------------------------------------------------------
replace_file(
    "core/views.py",
    '''from django.contrib import messages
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
''',
)

# --------------------------------------------------------------------------
# 5) Tarjeta de producto del inicio
# --------------------------------------------------------------------------
replace_file(
    "core/templates/core/includes/home_product_card.html",
    r'''{% with img=product.default_color %}
<div class="col-12 col-sm-6 col-md-4 col-lg-3">
    <div class="card h-100 border-0 shadow-sm rounded-4 overflow-hidden fd-hover">
        <a href="{{ product.get_absolute_url }}" class="fd-card-img d-block" style="height:250px;">
            {% if img %}<img src="{{ img.image.url }}" alt="{{ product.name }}" loading="lazy">{% endif %}
            {% if product.has_discount %}<span class="fd-badge">-{{ product.discount_percent }}%</span>{% endif %}
        </a>
        <div class="card-body d-flex flex-column p-4">
            <p class="text-muted small mb-1 text-uppercase">{{ product.category.name }}</p>
            <h5 class="card-title fw-bold mb-2 fd-title">{{ product.name }}</h5>
            <div class="mt-auto">
                {% if product.has_discount %}
                <span class="text-muted text-decoration-line-through small">${{ product.price|floatformat:0 }}</span>
                {% endif %}
                <span class="fs-4 fw-bold d-block fd-title">${{ product.current_price|floatformat:0 }}</span>
                <a href="{{ product.get_absolute_url }}" class="btn w-100 mt-3 fw-bold rounded-pill fd-btn-gold">Comprar</a>
            </div>
        </div>
    </div>
</div>
{% endwith %}
''',
)

# --------------------------------------------------------------------------
# 6) Portada completa
# --------------------------------------------------------------------------
replace_file(
    "core/templates/core/home.html",
    r'''{% extends "base.html" %}
{% load static %}

{% block title %}Inicio - {{ site_name }}{% endblock %}

{% block content %}

{% if not config or config.anuncio_activo %}
<div class="fd-announce">{{ config.anuncio_texto|default:"Somos importadores directos · Despachamos a toda Colombia" }}</div>
{% endif %}

<!-- HERO -->
{% if banners %}
<section class="hero-slider position-relative">
    <div id="bannerCarousel" class="carousel slide carousel-fade" data-bs-ride="carousel">
        <div class="carousel-indicators">
            {% for banner in banners %}
            <button type="button" data-bs-target="#bannerCarousel" data-bs-slide-to="{{ forloop.counter0 }}" class="{% if forloop.first %}active{% endif %}" aria-label="Slide {{ forloop.counter }}"></button>
            {% endfor %}
        </div>
        <div class="carousel-inner">
            {% for banner in banners %}
            <div class="carousel-item {% if forloop.first %}active{% endif %}">
                <div class="fd-hero" style="background-image: linear-gradient(rgba(16,38,76,.72), rgba(16,38,76,.72)), url('{{ banner.image.url }}');">
                    <div class="container">
                        <div class="col-lg-8">
                            {% if banner.subtitle %}<span class="badge bg-warning text-dark mb-3 px-3 py-2 rounded-pill fw-bold">OFERTA</span>{% endif %}
                            <h1 class="display-3 fw-bold text-white mb-4">{{ banner.title|default:config.hero_titulo }}</h1>
                            {% if banner.subtitle %}<p class="lead text-white mb-5" style="max-width:600px;">{{ banner.subtitle }}</p>{% endif %}
                            <a href="{% if banner.link_url %}{{ banner.link_url }}{% else %}{% url 'catalog:category_list' %}{% endif %}" class="btn btn-lg px-5 py-3 fw-bold rounded-pill fd-btn-gold">{% if banner.link_url %}Más información{% else %}{{ config.hero_boton_texto|default:"Ver Catálogo" }}{% endif %}</a>
                        </div>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
        {% if banners|length > 1 %}
        <button class="carousel-control-prev" type="button" data-bs-target="#bannerCarousel" data-bs-slide="prev"><span class="carousel-control-prev-icon" aria-hidden="true"></span><span class="visually-hidden">Anterior</span></button>
        <button class="carousel-control-next" type="button" data-bs-target="#bannerCarousel" data-bs-slide="next"><span class="carousel-control-next-icon" aria-hidden="true"></span><span class="visually-hidden">Siguiente</span></button>
        {% endif %}
    </div>
</section>
{% else %}
<section class="fd-hero" style="background-image: linear-gradient(rgba(16,38,76,.72), rgba(16,38,76,.72)), url('https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=1920&q=80');">
    <div class="container">
        <div class="col-lg-8">
            <h1 class="display-3 fw-bold text-white mb-4">{{ config.hero_titulo|default:"Muebles que transforman tu hogar" }}</h1>
            <p class="lead text-white mb-5" style="max-width:600px;">{{ config.hero_subtitulo|default:"Descubre diseños exclusivos, calidad excepcional y la mejor financiación." }}</p>
            <a href="{{ config.hero_boton_url|default:'/catalogo/' }}" class="btn btn-lg px-5 py-3 fw-bold rounded-pill fd-btn-gold">{{ config.hero_boton_texto|default:"Ver Catálogo" }}</a>
        </div>
    </div>
</section>
{% endif %}

<!-- BENEFICIOS -->
<section class="fd-benefits">
    <div class="container">
        <div class="row text-center text-white g-2">
            <div class="col-md-4"><span class="fw-bold">{{ config.beneficio_1|default:"DISEÑOS DE VANGUARDIA" }}</span></div>
            <div class="col-md-4"><span class="fw-bold">{{ config.beneficio_2|default:"IMPORTADORES EXCLUSIVOS" }}</span></div>
            <div class="col-md-4"><span class="fw-bold">{{ config.beneficio_3|default:"ENVÍOS A TODA COLOMBIA" }}</span></div>
        </div>
    </div>
</section>

<!-- CONFIANZA + MEDIOS DE PAGO -->
<section class="fd-proof">
    <div class="container text-center">
        <p class="fd-proof-text">{{ config.stats_texto|default:"Muebles con diseño, garantía y financiación para familias de toda Colombia" }}</p>
        <p class="text-uppercase small fw-semibold text-muted mb-3">Medios de pago</p>
        <div class="d-flex flex-wrap justify-content-center gap-2">
            <span class="fd-chip" style="color:#FF6600;">Addi</span>
            <span class="fd-chip" style="color:#004D9F;">Sistecrédito</span>
            <span class="fd-chip">Tarjeta crédito / débito</span>
            <span class="fd-chip">PSE</span>
            <span class="fd-chip">Pago con asesor</span>
        </div>
    </div>
</section>

<!-- CATEGORIAS -->
<section class="container py-5">
    <div class="text-center mb-5">
        <h2 class="display-5 fw-bold fd-title">{{ config.categorias_titulo|default:"Nuestras Categorías" }}</h2>
        <p class="text-muted">{{ config.categorias_subtitulo|default:"Explora cada línea de muebles y encuentra la pieza ideal." }}</p>
    </div>
    <div class="row g-4 justify-content-center">
        {% for category in categories %}
        <div class="col-12 col-sm-6 col-md-4 col-lg-3">
            <a href="{{ category.get_absolute_url }}" class="text-decoration-none">
                <div class="card h-100 border-0 shadow-sm rounded-4 overflow-hidden fd-hover">
                    <div class="fd-card-img" style="height:220px;">
                        {% if category.icon %}<img src="{{ category.icon.url }}" alt="{{ category.name }}" loading="lazy">{% endif %}
                    </div>
                    <div class="card-body text-center bg-white py-3">
                        <h5 class="card-title mb-1 fd-title">{{ category.name }}</h5>
                        <span class="fd-link">Ver colección →</span>
                    </div>
                </div>
            </a>
        </div>
        {% endfor %}
    </div>
</section>

<!-- OFERTAS -->
{% if offers %}
<section class="py-5" style="background:#f8f9fa;">
    <div class="container">
        <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-5">
            <div>
                <h2 class="display-5 fw-bold fd-title">{{ config.ofertas_titulo|default:"Ofertas Especiales" }}</h2>
                <p class="text-muted mb-0">{{ config.ofertas_subtitulo|default:"Aprovecha nuestros descuentos por tiempo limitado." }}</p>
            </div>
            {% if countdown_promo %}
            <div class="fd-countdown" data-end="{{ countdown_promo.ends_at|date:'c' }}">
                <small class="d-block text-uppercase fw-semibold mb-1">{{ countdown_promo.name }} termina en</small>
                <div class="d-flex gap-2">
                    <div><b data-u="d">00</b><span>días</span></div>
                    <div><b data-u="h">00</b><span>hrs</span></div>
                    <div><b data-u="m">00</b><span>min</span></div>
                    <div><b data-u="s">00</b><span>seg</span></div>
                </div>
            </div>
            {% endif %}
        </div>
        <div class="row g-4">
            {% for product in offers %}{% include "core/includes/home_product_card.html" %}{% endfor %}
        </div>
    </div>
</section>
{% endif %}

<!-- BANNERS PROMOCIONALES -->
<section class="container py-5">
    <div class="row g-4">
        {% for b in promos %}
        <div class="col-lg-6">
            <div class="fd-promo" {% if b.imagen_url %}style="background-image: linear-gradient(rgba(16,38,76,.62), rgba(16,38,76,.62)), url('{{ b.imagen_url }}');"{% endif %}>
                <div>
                    <h3 class="fw-bold text-white mb-2">{{ b.titulo }}</h3>
                    {% if b.texto %}<p class="text-white mb-4" style="max-width:420px;">{{ b.texto }}</p>{% endif %}
                    <a href="{{ b.boton_url }}" class="btn fw-bold rounded-pill px-4 fd-btn-gold">{{ b.boton_texto }}</a>
                </div>
            </div>
        </div>
        {% endfor %}
    </div>
</section>

<!-- NUEVOS -->
{% if nuevos %}
<section class="py-5" style="background:#f8f9fa;">
    <div class="container">
        <div class="mb-5">
            <h2 class="display-5 fw-bold fd-title">{{ config.nuevos_titulo|default:"Recién llegados" }}</h2>
            <p class="text-muted mb-0">{{ config.nuevos_subtitulo|default:"Las últimas piezas de nuestro catálogo." }}</p>
        </div>
        <div class="row g-4">
            {% for product in nuevos %}{% include "core/includes/home_product_card.html" %}{% endfor %}
        </div>
        <div class="text-center mt-5">
            <a href="{% url 'catalog:category_list' %}" class="btn btn-outline-dark rounded-pill px-5">Ver todo el catálogo</a>
        </div>
    </div>
</section>
{% endif %}

<!-- TEXTO DESTACADO / COMUNIDAD -->
{% if config.testimonio_texto or not config %}
<section class="fd-quote">
    <div class="container text-center">
        <blockquote class="fs-3 fw-semibold text-white mx-auto mb-3" style="max-width:820px;">“{{ config.testimonio_texto|default:"Cada pieza se elige pensando en tu hogar: diseño actual, buen precio y acompañamiento hasta la entrega." }}”</blockquote>
        <p class="mb-1 fw-bold" style="color:#f1c40f;">{{ config.testimonio_autor|default:"Family's Day Madrid" }}</p>
        {% if config.testimonio_dato %}<p class="text-white-50 mb-0">{{ config.testimonio_dato }}</p>{% endif %}
    </div>
</section>
{% endif %}

<!-- INSPIRACION -->
{% if inspiracion %}
<section class="container py-5">
    <div class="text-center mb-5">
        <h2 class="display-5 fw-bold fd-title">{{ config.inspiracion_titulo|default:"Inspírate" }}</h2>
        <p class="text-muted">{{ config.inspiracion_texto }}</p>
    </div>
    <div class="row g-4 justify-content-center">
        {% for img in inspiracion %}
        <div class="col-md-4">
            <div class="fd-inspire" data-src="{{ img.url }}" role="button" tabindex="0">
                <img src="{{ img.url }}" alt="Inspiración {{ forloop.counter }}" loading="lazy">
                <div class="fd-inspire-overlay"><i class="bi bi-zoom-in fs-2"></i></div>
            </div>
        </div>
        {% endfor %}
    </div>
</section>
{% endif %}

<div id="zoomModal" class="fd-zoom" role="dialog" aria-label="Imagen ampliada">
    <span class="fd-zoom-close" aria-label="Cerrar">&times;</span>
    <img id="zoomedImage" src="" alt="Imagen ampliada">
</div>

<!-- ALTO VOLUMEN + GUIAS -->
<section class="fd-bulk">
    <div class="container">
        <div class="text-center mb-5">
            <h2 class="fw-bold text-white mb-3">{{ config.mayorista_titulo|default:"¿Compras al por mayor o para proyectos?" }}</h2>
            <p class="text-white-50 mx-auto mb-4" style="max-width:640px;">{{ config.mayorista_texto|default:"Hoteles, oficinas y constructoras: te cotizamos por volumen con entrega programada." }}</p>
            <a href="https://wa.me/{{ site_whatsapp_number }}?text=Hola%2C%20quiero%20cotizar%20una%20compra%20por%20volumen" target="_blank" rel="noopener" class="btn btn-lg px-5 fw-bold rounded-pill fd-btn-gold">{{ config.mayorista_boton|default:"Cotizar por WhatsApp" }}</a>
        </div>
        <h3 class="text-white text-center fw-bold mb-4 mt-5">{{ config.guias_titulo|default:"Ideas para armar tu hogar" }}</h3>
        <div class="row g-4">
            {% for g in guias %}
            <div class="col-md-4">
                <a href="{{ g.enlace_url }}" class="fd-guia text-decoration-none" {% if g.imagen_url %}style="background-image: linear-gradient(rgba(10,20,40,.6), rgba(10,20,40,.75)), url('{{ g.imagen_url }}');"{% endif %}>
                    {% if g.etiqueta %}<span class="badge bg-warning text-dark mb-2 align-self-start">{{ g.etiqueta }}</span>{% endif %}
                    <h5 class="fw-bold text-white mb-2">{{ g.titulo }}</h5>
                    <span class="fw-semibold" style="color:#f1c40f;">{{ g.enlace_texto }}</span>
                </a>
            </div>
            {% endfor %}
        </div>
    </div>
</section>

<!-- LLAMADO FINAL -->
<section class="py-5 text-center" style="background:#f1c40f;">
    <div class="container">
        <h2 class="fw-bold fd-title mb-2">{{ config.cta_titulo|default:"Renueva tu hogar hoy" }}</h2>
        <p class="fd-title mb-4">{{ config.cta_texto|default:"Escríbenos y un asesor te ayuda a elegir, con financiación y envío a toda Colombia." }}</p>
        <a href="{% url 'catalog:category_list' %}" class="btn btn-lg px-5 fw-bold rounded-pill" style="background:#10264c;color:#fff;">Ver catálogo</a>
    </div>
</section>

<style>
    .fd-title { color:#1B2A4A; }
    .fd-announce { background:#000; color:#fff; padding:12px 16px; text-align:center; font-size:.95rem; font-weight:500; }
    .fd-hero { min-height:70vh; display:flex; align-items:center; background-size:cover; background-position:center; }
    .fd-hero h1 { text-shadow:2px 2px 8px rgba(0,0,0,.5); }
    .fd-btn-gold { background:#f1c40f; color:#1B2A4A; border:none; box-shadow:0 4px 15px rgba(241,196,15,.4); }
    .fd-btn-gold:hover { background:#d4ac0d; color:#1B2A4A; }
    .fd-benefits { background:#1a1a1a; padding:1.5rem 0; }
    .fd-proof { background:#fff; padding:2.5rem 0 1rem; }
    .fd-proof-text { font-size:1.25rem; font-weight:600; color:#1B2A4A; margin-bottom:1.5rem; }
    .fd-chip { background:#fff; border:1px solid #e3e6ea; border-radius:999px; padding:6px 16px; font-weight:700; font-size:.9rem; color:#1B2A4A; box-shadow:0 2px 6px rgba(0,0,0,.05); }
    .fd-bulk { background:#10264c; padding:4rem 0; }
    .fd-quote { background:linear-gradient(135deg,#10264c,#1B2A4A); padding:4rem 0; }
    .fd-link { color:#10264c; font-weight:600; font-size:.9rem; }
    .fd-hover { transition:transform .3s ease, box-shadow .3s ease; }
    .fd-hover:hover { transform:translateY(-8px); box-shadow:0 1rem 3rem rgba(0,0,0,.15) !important; }
    .fd-card-img { position:relative; overflow:hidden; background:#f8f9fa; }
    .fd-card-img img { width:100%; height:100%; object-fit:cover; transition:transform .4s ease; }
    .fd-hover:hover .fd-card-img img { transform:scale(1.08); }
    .fd-badge { position:absolute; top:12px; left:12px; background:#d62828; color:#fff; font-weight:700; padding:4px 12px; border-radius:999px; font-size:.9rem; }
    .fd-promo { min-height:300px; border-radius:20px; padding:2.5rem; display:flex; align-items:center; background:linear-gradient(135deg,#10264c,#2c4a7c); background-size:cover; background-position:center; }
    .fd-guia { min-height:200px; border-radius:18px; padding:1.5rem; display:flex; flex-direction:column; justify-content:flex-end; background:linear-gradient(135deg,#1B2A4A,#2c4a7c); background-size:cover; background-position:center; transition:transform .3s ease; }
    .fd-guia:hover { transform:translateY(-6px); }
    .fd-countdown { background:#10264c; color:#fff; padding:12px 18px; border-radius:14px; }
    .fd-countdown b { display:block; font-size:1.6rem; line-height:1; text-align:center; }
    .fd-countdown span { display:block; font-size:.65rem; text-transform:uppercase; text-align:center; opacity:.8; }
    .fd-inspire { position:relative; border-radius:16px; overflow:hidden; cursor:zoom-in; height:350px; box-shadow:0 4px 15px rgba(0,0,0,.1); }
    .fd-inspire img { width:100%; height:100%; object-fit:cover; transition:transform .5s ease; }
    .fd-inspire:hover img { transform:scale(1.08); }
    .fd-inspire-overlay { position:absolute; inset:0; background:rgba(16,38,76,.4); display:flex; align-items:center; justify-content:center; color:#fff; opacity:0; transition:opacity .3s ease; }
    .fd-inspire:hover .fd-inspire-overlay { opacity:1; }
    .fd-zoom { display:none; position:fixed; inset:0; z-index:10000; background:rgba(0,0,0,.9); align-items:center; justify-content:center; cursor:zoom-out; }
    .fd-zoom img { max-width:90%; max-height:90%; border-radius:8px; }
    .fd-zoom-close { position:absolute; top:16px; right:32px; color:#fff; font-size:48px; line-height:1; }
</style>

<script>
(function () {
    var modal = document.getElementById('zoomModal');
    var big = document.getElementById('zoomedImage');
    function close() { modal.style.display = 'none'; }
    document.querySelectorAll('.fd-inspire').forEach(function (el) {
        function open() { big.src = el.dataset.src; modal.style.display = 'flex'; }
        el.addEventListener('click', open);
        el.addEventListener('keydown', function (e) { if (e.key === 'Enter') open(); });
    });
    modal.addEventListener('click', close);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });

    var cd = document.querySelector('.fd-countdown');
    if (cd) {
        var end = new Date(cd.dataset.end).getTime();
        var q = function (u) { return cd.querySelector('[data-u="' + u + '"]'); };
        var pad = function (n) { return String(n).padStart(2, '0'); };
        var timer;
        function tick() {
            var s = Math.max(0, Math.floor((end - Date.now()) / 1000));
            q('d').textContent = pad(Math.floor(s / 86400));
            q('h').textContent = pad(Math.floor(s % 86400 / 3600));
            q('m').textContent = pad(Math.floor(s % 3600 / 60));
            q('s').textContent = pad(s % 60);
            if (s === 0) { clearInterval(timer); }
        }
        timer = setInterval(tick, 1000);
        tick();
    }
})();
</script>

{% endblock %}
''',
)

# --------------------------------------------------------------------------
# 7) Pie de pagina: medios de pago, datos de empresa, redes y newsletter
# --------------------------------------------------------------------------
replace_file(
    "templates/includes/footer.html",
    r'''<style>
    .pay-chip { background:#fff; color:#10264c; font-weight:700; font-size:.85rem; padding:6px 14px; border-radius:8px; }
    .footer-premium a.f-link { color:rgba(255,255,255,.6); text-decoration:none; }
    .footer-premium a.f-link:hover { color:#f1c40f; }
</style>
<footer class="footer-premium" style="background-color:#0d1b2a; color:#fff; padding:4rem 0 2rem;">
    <div class="container">
        <div class="text-center mb-5">
            <p class="text-white-50 mb-4">Aceptamos múltiples métodos de pago y crédito para tu comodidad.</p>
            <div class="d-flex flex-wrap justify-content-center gap-3 align-items-center">
                <span class="pay-chip" style="color:#FF6600;">Addi</span>
                <span class="pay-chip" style="color:#004D9F;">Sistecrédito</span>
                <span class="pay-chip">Tarjeta crédito / débito</span>
                <span class="pay-chip">PSE</span>
                <span class="pay-chip">Pago con asesor</span>
            </div>
        </div>

        <hr style="border-color:rgba(255,255,255,.1);">

        <div class="row g-4 mb-5 mt-3">
            <div class="col-md-3">
                <h5 class="fw-bold mb-3">{{ site_name }}</h5>
                <ul class="list-unstyled text-white-50 small mb-3">
                    <li class="mb-2">+{{ site_whatsapp_number }}</li>
                    {% if config.empresa_email %}<li class="mb-2">{{ config.empresa_email }}</li>{% endif %}
                    <li class="mb-2">{{ site_address }}</li>
                    {% if config.empresa_razon_social %}<li class="mb-1">{{ config.empresa_razon_social }}</li>{% endif %}
                    {% if config.empresa_nit %}<li>NIT {{ config.empresa_nit }}</li>{% endif %}
                </ul>
                <div class="d-flex gap-3 fs-4">
                    {% if site_facebook_url %}<a href="{{ site_facebook_url }}" target="_blank" rel="noopener" class="text-white" aria-label="Facebook"><i class="bi bi-facebook"></i></a>{% endif %}
                    <a href="https://www.instagram.com/familysdaymadrid" target="_blank" rel="noopener" class="text-white" aria-label="Instagram"><i class="bi bi-instagram"></i></a>
                    {% if site_tiktok_url %}<a href="{{ site_tiktok_url }}" target="_blank" rel="noopener" class="text-white" aria-label="TikTok"><i class="bi bi-tiktok"></i></a>{% endif %}
                </div>
            </div>
            <div class="col-md-3">
                <h6 class="fw-bold mb-3 text-warning">Políticas</h6>
                <ul class="list-unstyled">
                    <li class="mb-2"><a class="f-link" href="https://wa.me/{{ site_whatsapp_number }}?text=Hola%2C%20quiero%20radicar%20una%20PQR%20o%20consultar%20una%20garant%C3%ADa" target="_blank" rel="noopener">PQR y Garantías</a></li>
                    <li class="mb-2"><a class="f-link" href="https://wa.me/{{ site_whatsapp_number }}" target="_blank" rel="noopener">Datos de Contacto</a></li>
                </ul>
            </div>
            <div class="col-md-3">
                <h6 class="fw-bold mb-3 text-warning">Te puede interesar</h6>
                <ul class="list-unstyled">
                    <li class="mb-2"><a class="f-link" href="{% url 'core:home' %}">Inicio</a></li>
                    <li class="mb-2"><a class="f-link" href="{% url 'catalog:category_list' %}">Catálogo</a></li>
                </ul>
            </div>
            <div class="col-md-3">
                <h6 class="fw-bold mb-3 text-warning">Suscríbete a nuestro boletín</h6>
                <p class="text-white-50 small">Recibe nuestras ofertas y novedades.</p>
                <form method="post" action="{% url 'newsletter_subscribe' %}" class="d-flex gap-2">
                    {% csrf_token %}
                    <input type="email" name="email" required class="form-control form-control-sm" placeholder="Correo electrónico" aria-label="Correo electrónico">
                    <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute; left:-9999px;">
                    <button type="submit" class="btn btn-warning btn-sm fw-bold">Suscribirme</button>
                </form>
            </div>
        </div>

        <hr style="border-color:rgba(255,255,255,.1);">

        <div class="text-center text-white-50 small mt-4">
            &copy; {% now "Y" %} {{ site_name }}. Todos los derechos reservados.
        </div>
    </div>
</footer>
''',
)


if errors:
    print("\nNO SE ESCRIBIO NADA. Estos fragmentos no coinciden con tu codigo:\n")
    for e in errors:
        print("  -", e)
    print("\nPega esta salida en el chat y lo ajusto.")
    sys.exit(1)

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = ROOT / f"_backup_fase2_{stamp}"
for rel, (text, crlf) in plan.items():
    p = ROOT / rel
    if p.exists():
        dest = backup / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    p.parent.mkdir(parents=True, exist_ok=True)
    out = text.replace("\n", "\r\n") if crlf else text
    p.write_bytes(out.encode("utf-8"))
    print(f"  Escrito: {rel}")

gi = ROOT / ".gitignore"
gi_text = gi.read_text(encoding="utf-8") if gi.exists() else ""
if "_backup_" not in gi_text:
    gi.write_text(gi_text.rstrip("\n") + "\n_backup_*/\n", encoding="utf-8")

print(f"\nRespaldo en: {backup}")

env = dict(os.environ, DJANGO_DEBUG="True")
print("\nCreando migraciones...")
r = subprocess.run([sys.executable, "manage.py", "makemigrations", "core"], env=env)
if r.returncode != 0:
    sys.exit("makemigrations fallo. Restaura desde el respaldo y pega la salida en el chat.")
print("\nVerificando proyecto...")
r = subprocess.run([sys.executable, "manage.py", "check"], env=env)
if r.returncode != 0:
    sys.exit("check fallo. Restaura desde el respaldo y pega la salida en el chat.")

if not os.environ.get("FD_MAESTRO"):
  print("""
LISTO. Siguientes pasos:
  1) python manage.py migrate
  2) python manage.py runserver   -> revisa http://127.0.0.1:8000/
  3) En /admin/: edita Banners promocionales, Tarjetas de guia y Configuracion del Sitio.
  4) Si todo se ve bien:
       git add -A
       git commit -m "feat: portada completa, banners y guias editables, newsletter y pie de pagina"
       git push
""")
