"""
Integracion con Addi (compra a cuotas).

Flujo oficial de Addi para comercios en linea:
  1. Token OAuth (client credentials) en el servidor de autenticacion de Addi.
  2. POST /v1/online-applications con el pedido y el cliente. Addi responde con
     una redireccion (301/302, cabecera Location) a su flujo de credito.
  3. El cliente completa la solicitud en Addi y vuelve a /carrito/confirmacion/<id>/.
  4. Addi envia el resultado a la URL de aviso (callbackUrl) con el estado:
     APPROVED, REJECTED, DECLINED, ABANDONED o INTERNAL_ERROR.

Credenciales y URLs: Addi las entrega al firmar el convenio. Las URL por defecto
son las publicas de produccion y pruebas; si Addi te da otras, usa las variables
ADDI_AUTH_URL, ADDI_AUDIENCE y ADDI_API_URL.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import logging
import os

import requests
from django.conf import settings
from django.core.cache import cache

from .common import (
    build_reference,
    callback_url,
    cellphone,
    document_number,
    plain,
    product_image_url,
    return_url,
    split_name,
)

logger = logging.getLogger("payments")

GATEWAY = "addi"
CALLBACK_ROUTE = "/pagos/addi/aviso/"
TOKEN_CACHE_KEY = "addi:oauth-token"

ESTADOS_APROBADOS = {"APPROVED", "COMPLETED"}
ESTADOS_RECHAZADOS = {"REJECTED", "DECLINED", "ABANDONED", "INTERNAL_ERROR", "CANCELED", "CANCELLED"}


class AddiError(Exception):
    pass


def _urls():
    if settings.ADDI_SANDBOX:
        defaults = ("https://auth.addi-staging.com", "https://api.staging.addi.com", "https://api.addi-staging.com")
    else:
        defaults = ("https://auth.addi.com", "https://api.addi.com", "https://api.addi.com")
    return (
        os.environ.get("ADDI_AUTH_URL", defaults[0]).rstrip("/"),
        os.environ.get("ADDI_AUDIENCE", defaults[1]),
        os.environ.get("ADDI_API_URL", defaults[2]).rstrip("/"),
    )


def is_configured() -> bool:
    return bool(settings.ADDI_CLIENT_ID and settings.ADDI_CLIENT_SECRET)


def get_token() -> str:
    token = cache.get(TOKEN_CACHE_KEY)
    if token:
        return token
    auth_url, audience, _ = _urls()
    response = requests.post(
        f"{auth_url}/oauth/token",
        json={
            "client_id": settings.ADDI_CLIENT_ID,
            "client_secret": settings.ADDI_CLIENT_SECRET,
            "audience": audience,
            "grant_type": "client_credentials",
        },
        timeout=settings.PAYMENTS_TIMEOUT,
    )
    if response.status_code != 200:
        raise AddiError(f"Autenticación rechazada ({response.status_code}): {response.text[:300]}")
    data = response.json()
    token = data.get("access_token")
    if not token:
        raise AddiError("Addi no devolvió access_token.")
    cache.set(TOKEN_CACHE_KEY, token, max(60, int(data.get("expires_in", 3600)) - 120))
    return token


def build_payload(order) -> dict:
    first_name, last_name = split_name(order.customer_name)
    address = {
        "lineOne": plain(order.address, 60) or "Direccion",
        "city": plain(order.city, 40) or "Madrid",
        "country": "CO",
    }
    items = []
    for item in order.items.select_related("product__category").prefetch_related("product__colors"):
        product = item.product
        name = product.name + (f" {item.medida_nombre}" if item.medida_nombre else "")
        items.append(
            {
                "sku": f"FD-{product.pk}-{item.medida_id or 0}"[:50],
                "name": plain(name, 50),
                "quantity": str(item.quantity),
                "unitPrice": int(item.unit_price),
                "tax": 0,
                "pictureUrl": product_image_url(product),
                "category": "home",
                "brand": "Family's Day",
            }
        )
    return {
        "orderId": build_reference(order),
        "totalAmount": f"{order.total:.1f}",
        "shippingAmount": "0.0",
        "totalTaxesAmount": "0.0",
        "currency": "COP",
        "items": items,
        "client": {
            "idType": order.customer_document_type if order.customer_document_type in ("CC", "CE") else "CC",
            "idNumber": document_number(order),
            "firstName": first_name[:50],
            "lastName": last_name[:50],
            "email": (order.customer_email or "").strip().lower(),
            "cellphone": cellphone(order.customer_phone),
            "cellphoneCountryCode": "+57",
            "address": address,
        },
        "shippingAddress": address,
        "billingAddress": address,
        "allyUrlRedirection": {
            "logoUrl": f"{settings.SITE_URL}/static/img/favicon.svg",
            "callbackUrl": callback_url(order, GATEWAY, CALLBACK_ROUTE),
            "redirectionUrl": return_url(order),
        },
    }


def create_application(order) -> str:
    """Crea la solicitud en Addi y devuelve la URL a la que se redirige al cliente."""
    if not is_configured():
        raise AddiError("Addi no está configurado (faltan ADDI_CLIENT_ID / ADDI_CLIENT_SECRET).")
    _, _, api_url = _urls()
    response = requests.post(
        f"{api_url}/v1/online-applications",
        json=build_payload(order),
        headers={"Authorization": f"Bearer {get_token()}", "Content-Type": "application/json"},
        allow_redirects=False,
        timeout=settings.PAYMENTS_TIMEOUT,
    )
    if response.status_code in (301, 302, 303, 307, 308):
        location = response.headers.get("Location")
        if location:
            return location
    if 200 <= response.status_code < 300:
        try:
            data = response.json()
        except ValueError:
            data = {}
        url = (
            data.get("redirectionUrl")
            or data.get("applicationUrl")
            or ((data.get("_links") or {}).get("webRedirect") or {}).get("href")
        )
        if url:
            return url
    if response.status_code == 401:
        cache.delete(TOKEN_CACHE_KEY)
    raise AddiError(f"Addi respondió {response.status_code}: {response.text[:300]}")


def allowed_amounts(total) -> dict:
    """Consulta publica (opcional) de montos minimo/maximo que Addi financia al comercio."""
    if not settings.ADDI_ALLY_SLUG:
        return {}
    try:
        response = requests.get(
            f"https://channels-public-api.addi.com/allies/{settings.ADDI_ALLY_SLUG}/config",
            params={"requestedAmount": int(total)},
            timeout=5,
        )
        return response.json() if response.status_code == 200 else {}
    except Exception:
        return {}
