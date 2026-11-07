from django.contrib import admin
from django.urls import include, path

from core import views as core_views

urlpatterns = [
    path("pagos/", include("payments.urls")),
    path("newsletter/", core_views.newsletter_subscribe, name="newsletter_subscribe"),
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("catalogo/", include("catalog.urls")),
    path("carrito/", include("orders.urls")),
    path("cuenta/", include("accounts.urls")),
]
