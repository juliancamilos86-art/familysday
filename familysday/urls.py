from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("pagos/", include("payments.urls")),
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("catalogo/", include("catalog.urls")),
    path("carrito/", include("orders.urls")),
    path("cuenta/", include("accounts.urls")),
]
