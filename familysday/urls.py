"""
Rutas principales de Family's Day.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.contrib.staticfiles.storage import staticfiles_storage
from django.shortcuts import redirect
from django.urls import include, path

from core import views as core_views
from core.sitemaps import SITEMAPS

admin.site.site_header = "Family's Day · Panel de administración"
admin.site.site_title = "Family's Day"
admin.site.index_title = "Gestiona tu almacén de muebles"


def favicon(request):
    return redirect(staticfiles_storage.url("img/favicon.svg"), permanent=True)


urlpatterns = [
    path("favicon.ico", favicon, name="favicon"),
    path("pagos/", include("payments.urls")),
    path("newsletter/", core_views.newsletter_subscribe, name="newsletter_subscribe"),
    path("admin/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", core_views.robots_txt, name="robots_txt"),
    path("", include("core.urls")),
    path("catalogo/", include("catalog.urls")),
    path("carrito/", include("orders.urls")),
    path("cuenta/", include("accounts.urls")),
]
