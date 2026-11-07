from django.contrib import admin
from .models import BannerPromo, ConfiguracionSitio, Suscriptor, TarjetaGuia

@admin.register(ConfiguracionSitio)
class ConfiguracionSitioAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        # Solo permitir un registro (singleton)
        return not ConfiguracionSitio.objects.exists()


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
