"""
Integracion con Wompi (checkout hospedado + aviso de eventos firmado).

Flujo: se arma la URL del checkout de Wompi con una firma de integridad, el
cliente paga alli y Wompi (1) lo devuelve al sitio y (2) envia un evento firmado
a /pagos/wompi/eventos/. SOLO el evento firmado marca el pedido como pagado:
nunca se confia en la redireccion del navegador.

Wompi usa dos secretos distintos (dashboard.wompi.co > Desarrolladores):
  - Secreto de integridad -> WOMPI_INTEGRITY_SECRET (firma del checkout)
  - Secreto de eventos    -> WOMPI_EVENTS_SECRET    (verifica los eventos)

Documentacion oficial: https://docs.wompi.co/

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import hashlib
import hmac
from urllib.parse import urlencode

from django.conf import settings

from .common import build_reference, order_id_from_reference, return_url  # noqa: F401  (reexportadas)

CURRENCY = "COP"


def is_configured() -> bool:
    return bool(settings.WOMPI_PUBLIC_KEY and settings.WOMPI_INTEGRITY_SECRET)


def amount_in_cents(order) -> int:
    return int(order.total * 100)


def _integrity_signature(reference: str, cents: int, currency: str) -> str:
    raw = f"{reference}{cents}{currency}{settings.WOMPI_INTEGRITY_SECRET}"
    return hashlib.sha256(raw.encode()).hexdigest()


def build_checkout_url(order) -> str:
    if not is_configured():
        raise RuntimeError("Wompi no está configurado (faltan WOMPI_PUBLIC_KEY / WOMPI_INTEGRITY_SECRET).")

    cents = amount_in_cents(order)
    reference = build_reference(order)
    params = {
        "public-key": settings.WOMPI_PUBLIC_KEY,
        "currency": CURRENCY,
        "amount-in-cents": cents,
        "reference": reference,
        "signature:integrity": _integrity_signature(reference, cents, CURRENCY),
        "redirect-url": return_url(order),
    }
    if order.customer_email:
        params["customer-data:email"] = order.customer_email
    if order.customer_name:
        params["customer-data:full-name"] = order.customer_name[:100]
    return f"https://checkout.wompi.co/p/?{urlencode(params)}"


def _dig(data: dict, dotted: str):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def verify_event_signature(event: dict) -> bool:
    """
    Valida el checksum de un evento de Wompi: concatena los valores de
    signature.properties (tomados de event['data']), luego el timestamp y el
    secreto de eventos, y compara el SHA256 con signature.checksum.
    """
    secret = settings.WOMPI_EVENTS_SECRET
    signature = event.get("signature") or {}
    properties = signature.get("properties") or []
    checksum = signature.get("checksum") or ""
    timestamp = event.get("timestamp")
    if not secret or not properties or not checksum or timestamp is None:
        return False

    values = []
    for prop in properties:
        value = _dig(event.get("data") or {}, prop)
        if value is None:
            return False
        values.append(str(value))
    raw = "".join(values) + str(timestamp) + secret
    expected = hashlib.sha256(raw.encode()).hexdigest()
    return hmac.compare_digest(expected, str(checksum).lower())


__all__ = [
    "build_checkout_url",
    "build_reference",
    "order_id_from_reference",
    "verify_event_signature",
    "is_configured",
    "amount_in_cents",
]
