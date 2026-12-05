from django.contrib import admin
from .models import ConfiguracionSitio

@admin.register(ConfiguracionSitio)
class ConfiguracionSitioAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        # Solo permitir un registro (singleton)
        return not ConfiguracionSitio.objects.exists()