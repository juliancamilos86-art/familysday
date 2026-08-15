"""
Integracion con Wompi.

Wompi funciona con un "widget" de checkout hospedado por ellos: se le
arma una URL/firma con los datos de la transaccion y el cliente paga en su
plataforma, luego Wompi redirige de vuelta al sitio. Aqui se arma esa
URL de checkout; la confirmacion real del pago se recibe via webhook
(ver events_webhook en views_webhooks.py) porque nunca se debe confiar
solo en la redireccion del navegador para marcar un pedido como pagado.

Documentacion oficial: https://docs.wompi.co/
"""

import hashlib
from urllib.parse import urlencode

from django.conf import settings


def _build_integrity_signature(reference: str, amount_in_cents: int, currency: str) -> str:
    raw = f"{reference}{amount_in_cents}{currency}{settings.WOMPI_EVENTS_SECRET}"
    return hashlib.sha256(raw.encode()).hexdigest()


def build_checkout_url(order) -> str:
    amount_in_cents = int(order.total * 100)
    currency = "COP"
    reference = f"familysday-{order.id}"

    params = {
        "public-key": settings.WOMPI_PUBLIC_KEY,
        "currency": currency,
        "amount-in-cents": amount_in_cents,
        "reference": reference,
        "signature:integrity": _build_integrity_signature(reference, amount_in_cents, currency),
        "redirect-url": f"https://{settings.ALLOWED_HOSTS[0]}/carrito/confirmacion/{order.id}/",
    }

    base = "https://checkout.wompi.co/p/"
    return f"{base}?{urlencode(params)}"


def verify_webhook_signature(payload: dict, received_signature: str) -> bool:
    """
    Verifica que el webhook realmente venga de Wompi antes de marcar un
    pedido como pagado. Implementar segun el algoritmo de checksum que
    Wompi documenta para eventos (usa WOMPI_EVENTS_SECRET).
    """
    # TODO: implementar la validacion exacta del checksum de eventos de
    # Wompi cuando se tengan las credenciales reales de produccion.
    raise NotImplementedError(
        "Configura la verificacion de firma de eventos con las credenciales "
        "reales de Wompi antes de ir a produccion."
    )
