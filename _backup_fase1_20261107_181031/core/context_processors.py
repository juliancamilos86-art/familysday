from .models import ConfiguracionSitio

def site_settings(request):
    # Trae la configuración global (incluyendo el logo) para todas las plantillas
    config = ConfiguracionSitio.objects.first()
    return {
        'config': config,
    }