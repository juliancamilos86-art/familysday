"""Bloques del catalogo que se usan dentro de otras paginas (portada).

    {% load catalogo_tags %}{% ambientes_inicio %}{% vitrina_inicio %}

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""
from decimal import Decimal

from django import template

register = template.Library()


@register.inclusion_tag("catalog/includes/ambientes_inicio.html", takes_context=True)
def ambientes_inicio(context):
    from catalog.views import escenas_ambientes

    return {
        "escenas": escenas_ambientes(),
        "config": context.get("config"),
        "site_name": context.get("site_name", ""),
        "request": context.get("request"),
    }


@register.inclusion_tag("catalog/includes/vitrina_inicio.html")
def vitrina_inicio():
    """Vitrina de la portada: el mismo espacio con dos estilos que se revelan al pasar el mouse."""
    from catalog.models import Vitrina
    from catalog.views import ambientes_activos, armar_ambiente

    vitrina = Vitrina.objects.filter(is_active=True).select_related("ambiente_a", "ambiente_b").first()
    if not vitrina:
        return {"vitrina": None}
    ambientes = {a.pk: a for a in ambientes_activos() if a.pk in (vitrina.ambiente_a_id, vitrina.ambiente_b_id)}
    if len(ambientes) < 2:
        return {"vitrina": None}
    estados = []
    for clave, amb_id, titulo, etiqueta, descripcion in (
        ("a", vitrina.ambiente_a_id, vitrina.titulo_a, vitrina.etiqueta_a, vitrina.descripcion_a),
        ("b", vitrina.ambiente_b_id, vitrina.titulo_b, vitrina.etiqueta_b, vitrina.descripcion_b),
    ):
        amb = ambientes[amb_id]
        puntos = armar_ambiente(amb)
        if not descripcion:
            descripcion = " · ".join((p["label"] or p["p"].name) for p in puntos[:4])
        palabras = (titulo or "").split(" ", 1)
        estados.append(
            {
                "clave": clave,
                "ambiente": amb,
                "imagen": amb.image,
                "resaltado": palabras[0],
                "resto": palabras[1] if len(palabras) > 1 else "",
                "etiqueta": etiqueta,
                "nombre": amb.title or titulo,
                "descripcion": descripcion,
                "puntos": puntos,
                "total": sum((p["p"].current_price for p in puntos), Decimal("0")),
                "url": amb.get_absolute_url(),
            }
        )
    return {"vitrina": vitrina, "estados": estados}
