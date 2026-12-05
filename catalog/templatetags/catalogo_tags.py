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


@register.inclusion_tag("catalog/includes/vitrina_inicio.html", takes_context=True)
def vitrina_inicio(context):
    """
    Modelo de la portada (cama vestida): foto A con el mueble solo y, si existe, foto B con
    el mismo mueble vestido con sus accesorios. Cada pieza lleva su numero, precio y enlace.
    """
    from catalog.models import Vitrina
    from catalog.views import ambientes_activos, armar_ambiente

    vacio = {"vitrina": None}
    vitrina = Vitrina.objects.filter(is_active=True).select_related("ambiente_a", "ambiente_b").first()
    if not vitrina:
        return vacio
    ids = [x for x in (vitrina.ambiente_a_id, vitrina.ambiente_b_id) if x]
    ambientes = {a.pk: a for a in ambientes_activos() if a.pk in ids}
    if vitrina.ambiente_a_id not in ambientes:
        return vacio
    fuentes = [("a", vitrina.ambiente_a_id, vitrina.titulo_a, vitrina.etiqueta_a, vitrina.descripcion_a)]
    if vitrina.ambiente_b_id in ambientes:
        fuentes.append(("b", vitrina.ambiente_b_id, vitrina.titulo_b, vitrina.etiqueta_b, vitrina.descripcion_b))
    estados = []
    for clave, amb_id, titulo, etiqueta, descripcion in fuentes:
        amb = ambientes[amb_id]
        puntos = armar_ambiente(amb)
        palabras = (titulo or amb.title or "").split(" ", 1)
        estados.append(
            {
                "clave": clave,
                "ambiente": amb,
                "imagen": amb.image,
                "resaltado": palabras[0],
                "resto": palabras[1] if len(palabras) > 1 else "",
                "etiqueta": etiqueta or ("El mueble solo" if clave == "a" else "Con sus accesorios"),
                "nombre": amb.title or titulo,
                "descripcion": descripcion or amb.description,
                "puntos": puntos,
                "piezas": len(puntos),
                "total": sum((p["p"].current_price for p in puntos if not p["p"].precio_a_consultar), Decimal("0")),
                "url": amb.get_absolute_url(),
            }
        )
    return {
        "vitrina": vitrina,
        "estados": estados,
        "doble": len(estados) == 2,
        "site_name": context.get("site_name", ""),
    }
