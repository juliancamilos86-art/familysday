#!/usr/bin/env python3
"""
FAMILYSDAY - FASE 1
Corrige la tienda y agrega: promociones con fechas y cuenta regresiva,
portada rediseñada y editable, logo legible, pagos que ya no tumban el checkout.

Uso (desde la carpeta que contiene manage.py, con el venv activo):
    python aplicar_fase1.py

- Todo se calcula primero en memoria: si algun fragmento no coincide con tu codigo,
  NO se escribe nada y te dice cual fue.
- Respalda cada archivo en _backup_fase1_<fecha>/ antes de tocarlo.
- No hace commit ni push: pruebas con runserver y publicas tu.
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
# Ya aplicado?
# --------------------------------------------------------------------------
try:
    if "class Promotion" in load("catalog/models.py")[0]:
        sys.exit("La fase 1 ya esta aplicada en catalog/models.py. No hago nada.")
except FileNotFoundError:
    sys.exit("No encuentro catalog/models.py: ¿estas en la carpeta correcta?")

# --------------------------------------------------------------------------
# 1) catalog/models.py: promociones y precio vigente
# --------------------------------------------------------------------------
patch(
    "catalog/models.py",
    "from django.db import models\n",
    "from decimal import Decimal\n\n"
    "from django.core.validators import MaxValueValidator, MinValueValidator\n"
    "from django.db import models\n"
    "from django.db.models import Q\n"
    "from django.utils import timezone\n",
)

patch(
    "catalog/models.py",
    '''    @property
    def current_price(self):
        if self.is_on_offer and self.offer_price:
            return self.offer_price
        return self.price
''',
    '''    @property
    def best_promotion(self):
        """Mejor promocion vigente (por fechas) que aplica a este producto o a su categoria."""
        if not hasattr(self, "_best_promo"):
            now = timezone.now()
            self._best_promo = (
                Promotion.objects.filter(is_active=True, starts_at__lte=now, ends_at__gte=now)
                .filter(Q(products=self) | Q(categories=self.category_id))
                .distinct()
                .order_by("-percent")
                .first()
            )
        return self._best_promo

    @property
    def current_price(self):
        """El menor entre: precio normal, precio de oferta manual y precio con promocion."""
        candidates = [self.price]
        if self.is_on_offer and self.offer_price:
            candidates.append(self.offer_price)
        promo = self.best_promotion
        if promo:
            candidates.append((self.price * (100 - promo.percent) / 100).quantize(Decimal("1")))
        return min(candidates)

    @property
    def has_discount(self):
        return self.current_price < self.price

    @property
    def discount_percent(self):
        if not self.has_discount:
            return 0
        return int(round((1 - self.current_price / self.price) * 100))
''',
)

append(
    "catalog/models.py",
    '''

class Promotion(models.Model):
    """
    Descuento por porcentaje con fechas de inicio y fin. Aplica a los productos
    elegidos y/o a todos los productos de las categorias elegidas. Una promocion
    sin productos ni categorias no aplica a nada. Si un producto cae en varias
    promociones vigentes, gana la de mayor porcentaje. El precio con descuento
    se usa tambien en el carrito y en el cobro.
    """

    name = models.CharField("Nombre de la promocion", max_length=120)
    percent = models.PositiveSmallIntegerField(
        "Descuento (%)", validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    products = models.ManyToManyField(
        Product, blank=True, related_name="promotions", verbose_name="Productos"
    )
    categories = models.ManyToManyField(
        Category,
        blank=True,
        related_name="promotions",
        verbose_name="Categorias completas",
        help_text="Todos los productos de estas categorias entran en la promocion.",
    )
    starts_at = models.DateTimeField("Inicio")
    ends_at = models.DateTimeField("Fin")
    is_active = models.BooleanField("Activa", default=True)
    show_countdown = models.BooleanField("Mostrar cuenta regresiva en el inicio", default=True)

    class Meta:
        verbose_name = "Promocion"
        verbose_name_plural = "Promociones"
        ordering = ["-starts_at"]

    def __str__(self):
        return f"{self.name} (-{self.percent}%)"

    @property
    def is_running(self):
        now = timezone.now()
        return self.is_active and self.starts_at <= now <= self.ends_at
''',
)

# --------------------------------------------------------------------------
# 2) catalog/admin.py
# --------------------------------------------------------------------------
patch(
    "catalog/admin.py",
    "from .models import Category, Product, ProductColor, ProductGalleryImage, Banner, Review",
    "from django.utils import timezone\n\n"
    "from .models import Category, Product, ProductColor, ProductGalleryImage, Banner, Review, Promotion",
)
append(
    "catalog/admin.py",
    '''

@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ("name", "percent", "starts_at", "ends_at", "is_active", "estado")
    list_editable = ("is_active",)
    list_filter = ("is_active",)
    search_fields = ("name",)
    filter_horizontal = ("products", "categories")

    def estado(self, obj):
        now = timezone.now()
        if not obj.is_active:
            return "Pausada"
        if now < obj.starts_at:
            return "Programada"
        if now > obj.ends_at:
            return "Terminada"
        return "En curso"
    estado.short_description = "Estado"
''',
)

# --------------------------------------------------------------------------
# 3) core: campos editables, context processor (arregla site_name vacio), vista
# --------------------------------------------------------------------------
patch(
    "core/models.py",
    '    class Meta:\n        verbose_name = "Configuración del Sitio"\n',
    '''    # --- Franja de anuncio superior ---
    anuncio_activo = models.BooleanField("Mostrar franja de anuncio", default=True)
    anuncio_texto = models.CharField(
        "Texto de la franja de anuncio", max_length=150,
        default="Somos importadores directos · Despachamos a toda Colombia",
    )

    # --- Seccion para compras de alto volumen ---
    mayorista_titulo = models.CharField("Titulo alto volumen", max_length=120, default="¿Compras al por mayor o para proyectos?")
    mayorista_texto = models.TextField(
        "Texto alto volumen", blank=True,
        default="Hoteles, oficinas y constructoras: te cotizamos por volumen con entrega programada.",
    )
    mayorista_boton = models.CharField("Boton alto volumen", max_length=50, default="Cotizar por WhatsApp")

    # --- Llamado final ---
    cta_titulo = models.CharField("Titulo del llamado final", max_length=120, default="Renueva tu hogar hoy")
    cta_texto = models.TextField(
        "Texto del llamado final", blank=True,
        default="Escríbenos y un asesor te ayuda a elegir, con financiación y envío a toda Colombia.",
    )

''' + '    class Meta:\n        verbose_name = "Configuración del Sitio"\n',
)

replace_file(
    "core/context_processors.py",
    '''from django.conf import settings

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
''',
)

replace_file(
    "core/views.py",
    '''from django.shortcuts import render
from django.utils import timezone

from catalog.models import Banner, Category, Product, Promotion

from .models import ConfiguracionSitio


def home(request):
    banners = Banner.objects.filter(is_active=True)
    categories = Category.objects.all()
    config = ConfiguracionSitio.objects.first()

    # Productos con descuento vigente (oferta manual o promocion por fechas)
    productos = Product.objects.filter(is_active=True).select_related("category")
    offers = [p for p in productos if p.has_discount][:8]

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
            "config": config,
            "countdown_promo": countdown_promo,
            "inspiracion": inspiracion,
        },
    )
''',
)

# --------------------------------------------------------------------------
# 4) Portada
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
                            <a href="{% if banner.link_url %}{{ banner.link_url }}{% else %}{% url 'catalog:category_list' %}{% endif %}" class="btn btn-lg px-5 py-3 fw-bold rounded-pill fd-btn-gold">{% if banner.link_url %}Ver más{% else %}{{ config.hero_boton_texto|default:"Ver Catálogo" }}{% endif %}</a>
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

<!-- CATEGORIAS -->
<section class="container py-5 mt-3">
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
            {% for product in offers %}
            {% with img=product.default_color %}
            <div class="col-12 col-sm-6 col-md-4 col-lg-3">
                <div class="card h-100 border-0 shadow-sm rounded-4 overflow-hidden fd-hover">
                    <a href="{{ product.get_absolute_url }}" class="fd-card-img d-block" style="height:250px;">
                        {% if img %}<img src="{{ img.image.url }}" alt="{{ product.name }}" loading="lazy">{% endif %}
                        <span class="fd-badge">-{{ product.discount_percent }}%</span>
                    </a>
                    <div class="card-body d-flex flex-column p-4">
                        <p class="text-muted small mb-1 text-uppercase">{{ product.category.name }}</p>
                        <h5 class="card-title fw-bold mb-2 fd-title">{{ product.name }}</h5>
                        <div class="mt-auto">
                            <span class="text-muted text-decoration-line-through small">${{ product.price|floatformat:0 }}</span>
                            <span class="fs-4 fw-bold d-block fd-title">${{ product.current_price|floatformat:0 }}</span>
                            <a href="{{ product.get_absolute_url }}" class="btn w-100 mt-3 fw-bold rounded-pill fd-btn-gold">Comprar</a>
                        </div>
                    </div>
                </div>
            </div>
            {% endwith %}
            {% endfor %}
        </div>
        <div class="text-center mt-5">
            <a href="{% url 'catalog:category_list' %}" class="btn btn-outline-dark rounded-pill px-5">Ver todo el catálogo</a>
        </div>
    </div>
</section>
{% endif %}

<!-- ALTO VOLUMEN -->
<section class="fd-bulk">
    <div class="container text-center">
        <h2 class="fw-bold text-white mb-3">{{ config.mayorista_titulo|default:"¿Compras al por mayor o para proyectos?" }}</h2>
        <p class="text-white-50 mx-auto mb-4" style="max-width:640px;">{{ config.mayorista_texto|default:"Hoteles, oficinas y constructoras: te cotizamos por volumen con entrega programada." }}</p>
        <a href="https://wa.me/{{ site_whatsapp_number }}?text=Hola%2C%20quiero%20cotizar%20una%20compra%20por%20volumen" target="_blank" rel="noopener" class="btn btn-lg px-5 fw-bold rounded-pill fd-btn-gold">{{ config.mayorista_boton|default:"Cotizar por WhatsApp" }}</a>
    </div>
</section>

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

<!-- METODOS DE PAGO -->
<section class="container py-5">
    <div class="text-center mb-4">
        <h3 class="fw-bold fd-title">{{ config.confianza_titulo|default:"Compra con confianza" }}</h3>
        <p class="text-muted">{{ config.confianza_subtitulo|default:"Aceptamos múltiples métodos de pago y financiación." }}</p>
    </div>
    <div class="row justify-content-center g-3 text-center">
        <div class="col-6 col-md-3"><div class="p-3 border rounded-4 shadow-sm bg-white"><h5 class="fw-bold mb-0" style="color:#FF6600;">Addi</h5><small class="text-muted">Paga en cuotas</small></div></div>
        <div class="col-6 col-md-3"><div class="p-3 border rounded-4 shadow-sm bg-white"><h5 class="fw-bold mb-0" style="color:#004D9F;">Sistecrédito</h5><small class="text-muted">Financia tu compra</small></div></div>
        <div class="col-6 col-md-3"><div class="p-3 border rounded-4 shadow-sm bg-white"><h5 class="fw-bold mb-0 fd-title">Wompi</h5><small class="text-muted">Tarjeta / PSE</small></div></div>
        <div class="col-6 col-md-3"><div class="p-3 border rounded-4 shadow-sm bg-white"><h5 class="fw-bold mb-0 fd-title">Asesor</h5><small class="text-muted">Confirma por WhatsApp</small></div></div>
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
    .fd-bulk { background:#10264c; padding:4rem 0; }
    .fd-link { color:#10264c; font-weight:600; font-size:.9rem; }
    .fd-hover { transition:transform .3s ease, box-shadow .3s ease; }
    .fd-hover:hover { transform:translateY(-8px); box-shadow:0 1rem 3rem rgba(0,0,0,.15) !important; }
    .fd-card-img { position:relative; overflow:hidden; background:#f8f9fa; }
    .fd-card-img img { width:100%; height:100%; object-fit:cover; transition:transform .4s ease; }
    .fd-hover:hover .fd-card-img img { transform:scale(1.08); }
    .fd-badge { position:absolute; top:12px; left:12px; background:#d62828; color:#fff; font-weight:700; padding:4px 12px; border-radius:999px; font-size:.9rem; }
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
    // Zoom de imagenes de inspiracion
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

    // Cuenta regresiva de la promocion
    var cd = document.querySelector('.fd-countdown');
    if (cd) {
        var end = new Date(cd.dataset.end).getTime();
        var q = function (u) { return cd.querySelector('[data-u="' + u + '"]'); };
        var pad = function (n) { return String(n).padStart(2, '0'); };
        function tick() {
            var s = Math.max(0, Math.floor((end - Date.now()) / 1000));
            q('d').textContent = pad(Math.floor(s / 86400));
            q('h').textContent = pad(Math.floor(s % 86400 / 3600));
            q('m').textContent = pad(Math.floor(s % 3600 / 60));
            q('s').textContent = pad(s % 60);
            if (s === 0) { clearInterval(timer); }
        }
        var timer = setInterval(tick, 1000);
        tick();
    }
})();
</script>

{% endblock %}
''',
)

# --------------------------------------------------------------------------
# 5) Logo legible, iconos, logos de pago del pie
# --------------------------------------------------------------------------
patch(
    "templates/includes/navbar.html",
    '<img src="{{ config.logo.url }}" alt="{{ site_name }}" style="max-height: 55px; width: auto; object-fit: contain;">',
    '<span class="d-inline-flex align-items-center" style="background:#fff; padding:6px 14px; border-radius:12px;">'
    '<img src="{{ config.logo.url }}" alt="{{ site_name }}" style="max-height: 44px; width: auto; object-fit: contain;"></span>',
)

patch(
    "templates/base.html",
    "{% block extra_css %}{% endblock %}",
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">\n'
    "    {% block extra_css %}{% endblock %}",
)

patch_re(
    "templates/includes/footer.html",
    r'<img src="https://upload\.wikimedia\.org[^"]*" alt="([^"]*)"[^>]*>',
    r'<span class="pay-chip">\1</span>',
)
patch(
    "templates/includes/footer.html",
    '<footer class="footer-premium"',
    '<style>.pay-chip{background:#fff;color:#10264c;font-weight:700;font-size:.85rem;padding:6px 14px;border-radius:8px;}</style>\n'
    '<footer class="footer-premium"',
)

# --------------------------------------------------------------------------
# 6) Carrito: siempre al precio vigente (incluye promociones)
# --------------------------------------------------------------------------
replace_file(
    "orders/cart.py",
    '''"""
Carrito de compras simple guardado en la sesion del navegador.
La sesion guarda solo ids y cantidades: el precio se recalcula en cada lectura
desde el producto (Product.current_price), asi las promociones, su inicio y su
fin se reflejan en el carrito y en el cobro sin precios viejos.
"""

from decimal import Decimal

from catalog.models import Product, ProductColor

SESSION_KEY = "cart"


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(SESSION_KEY)
        if cart is None:
            cart = self.session[SESSION_KEY] = {}
        self.cart = cart

    def add(self, product: Product, color: ProductColor = None, quantity: int = 1):
        key = f"{product.id}-{color.id if color else 0}"
        if key in self.cart:
            self.cart[key]["quantity"] += quantity
        else:
            self.cart[key] = {
                "product_id": product.id,
                "color_id": color.id if color else None,
                "quantity": quantity,
            }
        self.save()

    def remove(self, key: str):
        if key in self.cart:
            del self.cart[key]
            self.save()

    def save(self):
        self.session[SESSION_KEY] = self.cart
        self.session.modified = True

    def clear(self):
        self.session[SESSION_KEY] = {}
        self.session.modified = True

    def __iter__(self):
        product_ids = [item["product_id"] for item in self.cart.values()]
        products = Product.objects.filter(id__in=product_ids).in_bulk()
        color_ids = [item["color_id"] for item in self.cart.values() if item.get("color_id")]
        colors = ProductColor.objects.filter(id__in=color_ids).in_bulk()

        for key, item in self.cart.items():
            product = products.get(item["product_id"])
            if product is None:  # producto borrado: se ignora
                continue
            data = item.copy()
            data["key"] = key
            data["product"] = product
            data["color"] = colors.get(item["color_id"]) if item.get("color_id") else None
            data["unit_price"] = product.current_price
            data["subtotal"] = data["unit_price"] * item["quantity"]
            yield data

    def __len__(self):
        return sum(item["quantity"] for item in self.cart.values())

    def get_total(self) -> Decimal:
        return sum((item["subtotal"] for item in self), Decimal("0"))
''',
)

# --------------------------------------------------------------------------
# 7) Checkout: una pasarela caida ya no pierde el carrito ni da error 500
# --------------------------------------------------------------------------
patch("orders/views.py", "import urllib.parse\n", "import logging\nimport urllib.parse\n", 1)
patch(
    "orders/views.py",
    "from .models import Order, OrderItem\n",
    "from .models import Order, OrderItem\n\nlogger = logging.getLogger(__name__)\n",
)
patch_between(
    "orders/views.py",
    "        # --- LÓGICA DE PAGOS ---\n",
    "        # --- LÓGICA DE WHATSAPP",
    '''        # --- LÓGICA DE PAGOS ---
        # Si la pasarela falla o faltan credenciales, el pedido NO se pierde:
        # se sigue al flujo de WhatsApp con asesor y el carrito se vacia al final.
        gateway_url = None
        try:
            if order.payment_method == "WOMPI":
                gateway_url = wompi.build_checkout_url(order)
            elif order.payment_method == "ADDI":
                gateway_url = AddiGateway.crear_pago(order).get("redirect_url")
            elif order.payment_method == "SISTECREDITO":
                gateway_url = SistecreditoGateway.crear_pago(order).get("redirectUrl")
        except Exception:
            logger.exception("Fallo al iniciar el pago del pedido %s", order.id)

        if gateway_url:
            cart.clear()
            return redirect(gateway_url)

''',
)

# --------------------------------------------------------------------------
# 8) Pasarelas: usan los campos reales de Order (antes daban AttributeError)
# --------------------------------------------------------------------------
replace_file(
    "payments/addi.py",
    '''import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def _split_name(full_name):
    parts = (full_name or "").split()
    if not parts:
        return "", ""
    return parts[0], " ".join(parts[1:])


class AddiGateway:
    """
    Integracion con Addi.
    OJO: la URL y el payload son un esqueleto. Confirmalos con la documentacion
    y las credenciales de tu convenio con Addi antes de activarlo en produccion.
    Sin ADDI_API_KEY devuelve error y el checkout sigue por WhatsApp con asesor.
    """

    BASE_URL = "https://api.addi.com/v1"

    @classmethod
    def crear_pago(cls, order):
        if not settings.ADDI_API_KEY:
            logger.warning("Addi no configurado: falta ADDI_API_KEY.")
            return {"error": "Addi no está disponible en este momento."}

        first_name, last_name = _split_name(order.customer_name)
        headers = {
            "Authorization": f"Bearer {settings.ADDI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "amount": float(order.total),
            "currency": "COP",
            "client": {
                "name": first_name,
                "last_name": last_name,
                "email": order.customer_email,
                "phone": order.customer_phone,
            },
            "order_id": str(order.id),
            "redirect_url": f"{settings.SITE_URL}/pagos/addi/retorno/",
        }
        try:
            response = requests.post(f"{cls.BASE_URL}/transactions", json=payload, headers=headers, timeout=10)
            if response.status_code in (200, 201):
                return response.json()
            logger.error("Error Addi %s: %s", response.status_code, response.text)
            return {"error": "No se pudo iniciar el pago con Addi."}
        except Exception as exc:
            logger.error("Excepcion Addi: %s", exc)
            return {"error": "Error de conexión con Addi."}

    @classmethod
    def verificar_estado(cls, transaction_id):
        if not settings.ADDI_API_KEY:
            return None
        headers = {"Authorization": f"Bearer {settings.ADDI_API_KEY}"}
        try:
            response = requests.get(f"{cls.BASE_URL}/transactions/{transaction_id}", headers=headers, timeout=10)
            return response.json() if response.status_code == 200 else None
        except Exception:
            return None
''',
)

replace_file(
    "payments/sistecredito.py",
    '''import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def _split_name(full_name):
    parts = (full_name or "").split()
    if not parts:
        return "", ""
    return parts[0], " ".join(parts[1:])


class SistecreditoGateway:
    """
    Integracion con Sistecredito.
    OJO: la URL y el payload son un esqueleto. Confirmalos con la documentacion
    y las credenciales de tu convenio con Sistecredito antes de activarlo.
    Sin SISTECREDITO_API_KEY devuelve error y el checkout sigue por WhatsApp.
    El numero de documento hoy no se pide en el checkout (Order no lo guarda).
    """

    BASE_URL = "https://api.sistecredito.com/v1"

    @classmethod
    def crear_pago(cls, order):
        if not settings.SISTECREDITO_API_KEY:
            logger.warning("Sistecredito no configurado: falta SISTECREDITO_API_KEY.")
            return {"error": "Sistecrédito no está disponible en este momento."}

        first_name, last_name = _split_name(order.customer_name)
        headers = {
            "X-Api-Key": settings.SISTECREDITO_API_KEY,
            "Content-Type": "application/json",
        }
        payload = {
            "total": float(order.total),
            "orderId": str(order.id),
            "customer": {
                "document": getattr(order, "document_number", ""),
                "name": first_name,
                "lastName": last_name,
                "email": order.customer_email,
            },
            "callbackUrl": f"{settings.SITE_URL}/pagos/sistecredito/retorno/",
        }
        try:
            response = requests.post(f"{cls.BASE_URL}/payments", json=payload, headers=headers, timeout=10)
            if response.status_code in (200, 201):
                return response.json()
            logger.error("Error Sistecredito %s: %s", response.status_code, response.text)
            return {"error": "No se pudo iniciar el pago con Sistecrédito."}
        except Exception as exc:
            logger.error("Excepcion Sistecredito: %s", exc)
            return {"error": "Error de conexión con Sistecrédito."}
''',
)

patch("payments/views.py", '"orders:cart"', '"orders:cart_detail"', count=-1)
patch(
    "payments/views.py",
    "Pago con Addi procesado. Verifica tu correo.",
    "Recibimos tu solicitud con Addi. Te confirmaremos el estado del pedido por WhatsApp.",
)
patch(
    "payments/views.py",
    "Pago con Sistecrédito procesado. Verifica tu correo.",
    "Recibimos tu solicitud con Sistecrédito. Te confirmaremos el estado del pedido por WhatsApp.",
)

patch(
    ".env.example",
    "SISTECREDITO_BASE_URL=",
    "SISTECREDITO_BASE_URL=\n\n# Addi (convenio comercial)\nADDI_API_KEY=\n\n"
    "# URL publica del sitio (callbacks de pago)\nSITE_URL=https://familysday-madrid.onrender.com",
)

# --------------------------------------------------------------------------
# Resultado del plan
# --------------------------------------------------------------------------
if errors:
    print("\nNO SE ESCRIBIO NADA. Estos fragmentos no coinciden con tu codigo:\n")
    for e in errors:
        print("  -", e)
    print("\nPega esta salida en el chat y lo ajusto.")
    sys.exit(1)

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = ROOT / f"_backup_fase1_{stamp}"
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
r = subprocess.run([sys.executable, "manage.py", "makemigrations", "core", "catalog"], env=env)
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
  3) En /admin/: crea una Promocion (porcentaje, fechas, productos o categorias).
  4) Si todo se ve bien:
       git add -A
       git commit -m "feat: promociones con fechas, portada editable, logo legible y checkout robusto"
       git push
""")
