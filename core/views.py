from django.shortcuts import render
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
