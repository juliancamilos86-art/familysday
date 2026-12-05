"""
Administracion del contenido editable del sitio.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import csv

from django.contrib import admin
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .models import BannerPromo, ConfiguracionSitio, MedioPago, PaginaInformativa, Suscriptor, TarjetaGuia


@admin.register(ConfiguracionSitio)
class ConfiguracionSitioAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Marca", {"fields": ("logo",)}),
        ("Franja de anuncio", {"fields": ("anuncio_activo", "anuncio_texto")}),
        ("Portada sin banners (hero)", {"fields": ("hero_titulo", "hero_subtitulo", "hero_boton_texto", "hero_boton_url")}),
        ("Beneficios y confianza", {"fields": ("beneficio_1", "beneficio_2", "beneficio_3", "stats_texto", "confianza_titulo", "confianza_subtitulo")}),
        ("Secciones de la portada", {"fields": (
            "categorias_titulo", "categorias_subtitulo", "ambientes_titulo", "ambientes_subtitulo",
            "ofertas_titulo", "ofertas_subtitulo", "nuevos_titulo", "nuevos_subtitulo", "guias_titulo",
        )}),
        ("Texto destacado", {"fields": ("testimonio_texto", "testimonio_autor", "testimonio_dato")}),
        ("Inspírate (galería)", {"fields": ("inspiracion_titulo", "inspiracion_texto", "inspiracion_imagen_1", "inspiracion_imagen_2", "inspiracion_imagen_3")}),
        ("Proyectos y cierre", {"fields": ("mayorista_titulo", "mayorista_texto", "mayorista_boton", "cta_titulo", "cta_texto")}),
        ("Guía de medidas (ficha de producto)", {"fields": ("guia_medidas",)}),
        ("Empresa (pie de página)", {"fields": ("empresa_razon_social", "empresa_nit", "empresa_email", "horario")}),
    )

    def has_add_permission(self, request):
        return not ConfiguracionSitio.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        """Con un solo registro, la lista lleva directo a editarlo."""
        config = ConfiguracionSitio.objects.first()
        if config:
            return redirect(reverse("admin:core_configuracionsitio_change", args=[config.pk]))
        return super().changelist_view(request, extra_context)


@admin.register(BannerPromo)
class BannerPromoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(TarjetaGuia)
class TarjetaGuiaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "etiqueta", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(PaginaInformativa)
class PaginaInformativaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "slug", "orden", "activa", "ver")
    list_editable = ("orden", "activa")
    prepopulated_fields = {"slug": ("titulo",)}

    @admin.display(description="")
    def ver(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">Ver página</a>', obj.get_absolute_url())


@admin.action(description="Descargar los correos seleccionados (CSV)")
def exportar_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="suscriptores.csv"'
    response.write("﻿")
    writer = csv.writer(response)
    writer.writerow(["correo", "fecha"])
    for s in queryset:
        writer.writerow([s.email, s.creado.strftime("%Y-%m-%d %H:%M")])
    return response


@admin.register(Suscriptor)
class SuscriptorAdmin(admin.ModelAdmin):
    list_display = ("email", "creado")
    search_fields = ("email",)
    readonly_fields = ("creado",)
    actions = [exportar_csv]


@admin.register(MedioPago)
class MedioPagoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "detalle", "orden", "activo", "logo")
    list_editable = ("orden", "activo")

    @admin.display(description="Logo")
    def logo(self, obj):
        if not obj.imagen:
            return "-"
        return format_html('<img src="{}" style="height:28px;width:auto;" alt="">', obj.imagen.url)
