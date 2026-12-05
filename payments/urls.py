from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("wompi/eventos/", views.wompi_events, name="wompi_events"),
    path("addi/aviso/", views.addi_callback, name="addi_callback"),
    path("sistecredito/aviso/", views.sistecredito_callback, name="sistecredito_callback"),
    # Compatibilidad con enlaces de la version anterior
    path("addi/retorno/", views.retorno_legacy, name="addi_retorno"),
    path("sistecredito/retorno/", views.retorno_legacy, name="sistecredito_retorno"),
]
