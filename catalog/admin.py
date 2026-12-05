"""
Administracion del catalogo de Family's Day.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.contrib import admin
from django.db.models import Count
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from .models import (
    Ambiente,
    AmbienteItem,
    Banner,
    Category,
    Product,
    ProductColor,
    ProductGalleryImage,
    ProductMedida,
    Promotion,
    Review,
    Vitrina,
)


def _miniatura(imagen, ancho=60, alto=60, radio=8):
    if not imagen:
        return "-"
    try:
        url = imagen.build_url(width=ancho * 2, crop="limit")
    except Exception:
        url = getattr(imagen, "url", "")
    return format_html(
        '<img src="{}" style="width:{}px;height:{}px;object-fit:cover;border-radius:{}px;" alt="">', url, ancho, alto, radio
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("imagen", "name", "order", "muebles")
    list_display_links = ("imagen", "name")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_n=Count("products"))

    @admin.display(description="Imagen")
    def imagen(self, obj):
        return _miniatura(obj.icon, 80, 50)

    @admin.display(description="Muebles", ordering="_n")
    def muebles(self, obj):
        return obj._n


class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1
    fields = ("name", "hex_code", "image", "is_default", "order")


class ProductMedidaInline(admin.TabularInline):
    model = ProductMedida
    extra = 2
    fields = ("name", "recargo", "is_available", "order")
    verbose_name = "Medida o presentación (opcional)"
    verbose_name_plural = "Medidas o presentaciones (opcional: camas, colchones, sofás por puestos...)"


class GalleryInline(admin.TabularInline):
    model = ProductGalleryImage
    extra = 2


@admin.register(ProductColor)
class ProductColorAdmin(admin.ModelAdmin):
    """Aqui se agregan las fotos extra (detalles, texturas, otros angulos) de cada color."""

    list_display = ("miniatura", "product", "name", "hex_code", "is_default", "fotos")
    list_display_links = ("miniatura", "product")
    list_filter = ("product__category",)
    search_fields = ("product__name", "name")
    inlines = [GalleryInline]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("product").annotate(_n=Count("gallery"))

    @admin.display(description="Foto")
    def miniatura(self, obj):
        return _miniatura(obj.image)

    @admin.display(description="Fotos extra", ordering="_n")
    def fotos(self, obj):
        return obj._n


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("image_preview", "name", "category", "precio", "is_on_offer", "destacado", "is_active")
    list_display_links = ("image_preview", "name")
    list_filter = ("category", "is_on_offer", "destacado", "is_active")
    list_editable = ("is_on_offer", "destacado", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductColorInline, ProductMedidaInline]
    search_fields = ("name", "description", "material")
    list_select_related = ("category",)
    fieldsets = (
        (None, {"fields": ("category", "name", "slug", "description")}),
        ("Precio", {"fields": ("price", ("is_on_offer", "offer_price"))}),
        ("Ficha técnica (se muestra solo lo que llenes)", {"fields": ("material", "dimensiones", "garantia", "tiempo_entrega")}),
        ("Publicación", {"fields": ("is_active", "destacado")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("colors")

    @admin.display(description="Imagen")
    def image_preview(self, obj):
        color = obj.default_color
        return _miniatura(color.image if color else None)

    @admin.display(description="Precio", ordering="price")
    def precio(self, obj):
        texto = f"${int(obj.price):,}".replace(",", ".")
        if obj.is_on_offer and obj.offer_price:
            oferta = f"${int(obj.offer_price):,}".replace(",", ".")
            return format_html('<s style="opacity:.6">{}</s> <b>{}</b>', texto, oferta)
        return texto


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("image_preview", "title", "etiqueta", "is_active", "order", "con_efecto")
    list_display_links = ("image_preview", "title")
    list_editable = ("is_active", "order")
    list_filter = ("is_active",)
    search_fields = ("title", "subtitle")
    fieldsets = (
        (None, {"fields": ("title", "subtitle", "etiqueta", "image", "link_url")}),
        ("Efecto al pasar el mouse (opcional)", {"fields": ("imagen_revelar",)}),
        ("Publicación", {"fields": ("is_active", "order")}),
    )

    @admin.display(description="Vista previa")
    def image_preview(self, obj):
        return _miniatura(obj.image, 120, 60)

    @admin.display(description="Estela", boolean=True)
    def con_efecto(self, obj):
        return bool(obj.imagen_revelar)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "is_approved", "created_at")
    list_filter = ("is_approved", "rating")
    list_editable = ("is_approved",)
    search_fields = ("product__name", "user__username", "comment")


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ("name", "percent", "starts_at", "ends_at", "is_active", "show_countdown", "estado")
    list_editable = ("is_active", "show_countdown")
    list_filter = ("is_active",)
    search_fields = ("name",)
    filter_horizontal = ("products", "categories")

    @admin.display(description="Estado")
    def estado(self, obj):
        now = timezone.now()
        if not obj.is_active:
            return "Pausada"
        if now < obj.starts_at:
            return "Programada"
        if now > obj.ends_at:
            return "Terminada"
        return "En curso"


class AmbienteItemInline(admin.TabularInline):
    model = AmbienteItem
    extra = 3
    fields = ("product", "label", "pos_x", "pos_y", "order")
    autocomplete_fields = ("product",)


@admin.register(Ambiente)
class AmbienteAdmin(admin.ModelAdmin):
    list_display = ("miniatura", "title", "category", "num_muebles", "is_active", "order")
    list_display_links = ("miniatura", "title")
    list_editable = ("is_active", "order")
    list_filter = ("category", "is_active")
    list_select_related = ("category",)
    search_fields = ("title",)
    fields = ("title", "category", "description", "image", "is_active", "order", "ubicar_numeros")
    readonly_fields = ("ubicar_numeros",)
    inlines = [AmbienteItemInline]

    class Media:
        css = {"all": ("css/admin-ambiente.css",)}
        js = ("js/admin-ambiente.js",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_n=Count("items"))

    @admin.display(description="Foto")
    def miniatura(self, obj):
        return _miniatura(obj.image, 90, 60)

    @admin.display(description="Muebles", ordering="_n")
    def num_muebles(self, obj):
        return getattr(obj, "_n", 0)

    @admin.display(description="Ubicar los números")
    def ubicar_numeros(self, obj):
        if not obj or not obj.pk or not obj.image:
            return (
                "Primero sube la foto del ambiente, agrega los muebles en la tabla de abajo y pulsa "
                "«Guardar y continuar editando». Luego ubicas cada número con un clic sobre la foto."
            )
        return format_html(
            '<div class="lookpick" data-lookpick><img src="{}" alt="Foto del ambiente" draggable="false">'
            '<div class="lookpick__dots" data-lookpick-dots></div></div>'
            '<p class="lookpick__help" data-lookpick-help>1) Haz clic en la fila de un mueble (tabla de abajo). '
            '2) Haz clic en la foto justo sobre ese mueble: su número queda ahí. '
            '3) Repite con cada mueble y pulsa Guardar. Puedes volver a hacer clic para moverlo.</p>',
            obj.image.build_url(width=1400, crop="limit"),
        )


@admin.register(Vitrina)
class VitrinaAdmin(admin.ModelAdmin):
    list_display = ("__str__", "ambiente_a", "ambiente_b", "is_active", "order")
    list_editable = ("is_active", "order")
    autocomplete_fields = ("ambiente_a", "ambiente_b")
    fieldsets = (
        ("Fotos del modelo (A: el mueble solo, B: vestido con sus accesorios)", {"fields": ("ambiente_a", "ambiente_b", "vista_previa")}),
        ("Textos de la foto A", {"fields": ("titulo_a", "etiqueta_a", "descripcion_a")}),
        ("Textos de la foto B", {"fields": ("titulo_b", "etiqueta_b", "descripcion_b")}),
        ("Publicación", {"fields": ("is_active", "order")}),
    )
    readonly_fields = ("vista_previa",)

    @admin.display(description="Vista previa")
    def vista_previa(self, obj):
        if not obj or not obj.pk:
            return "Guarda para ver las fotos lado a lado."
        partes = [
            (amb.image.build_url(height=360, crop="limit"), etiqueta)
            for etiqueta, amb in (("A", obj.ambiente_a), ("B", obj.ambiente_b))
            if amb and amb.image
        ]
        if not partes:
            return "Los ambientes no tienen foto."
        return format_html_join(
            "",
            '<figure style="display:inline-block;margin:0 12px 0 0;text-align:center">'
            '<img src="{}" style="height:180px;border-radius:8px"><figcaption>Foto {}</figcaption></figure>',
            partes,
        )
