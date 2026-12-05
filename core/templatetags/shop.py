"""
Filtros disponibles en todas las plantillas (ver TEMPLATES.OPTIONS.builtins).

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def cop(value):
    """Precio en pesos colombianos: 849900 -> $849.900. Un precio en 0 se muestra como "Precio a consultar"."""
    try:
        n = int(Decimal(str(value)).quantize(Decimal("1")))
    except (InvalidOperation, ValueError, TypeError):
        return ""
    if n <= 0:
        return "Precio a consultar"
    return "$" + f"{n:,}".replace(",", ".")


@register.filter
def cdn(resource, spec="w_640"):
    """Version liviana de una imagen de Cloudinary: {{ foto|cdn:"w_520" }} -> ancho maximo 520 px."""
    if not resource:
        return ""
    try:
        ancho = int(str(spec).replace("w_", ""))
        return resource.build_url(width=ancho, crop="limit", quality="auto", fetch_format="auto", secure=True)
    except Exception:
        return getattr(resource, "url", "") or ""


@register.filter
def cuotas(value, meses=12):
    """Valor aproximado de una cuota mensual (informativo): {{ precio|cuotas:12 }}"""
    try:
        meses = int(meses) or 12
        return cop(Decimal(str(value)) / meses)
    except (InvalidOperation, ValueError, TypeError, ZeroDivisionError):
        return ""
