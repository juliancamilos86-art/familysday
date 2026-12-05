"""
Utilidades compartidas por las pasarelas de pago.

- Token por pedido para los avisos (webhooks) de Addi y Sistecredito: esas
  pasarelas no firman sus avisos, asi que cada URL de aviso lleva un token
  HMAC propio del pedido. Sin el token correcto el aviso se rechaza.
- Datos del cliente normalizados (sin tildes, longitudes maximas, celular de 10
  digitos) porque ambas pasarelas rechazan datos con formato distinto.
- Cambio de estado del pedido en un solo lugar: nunca se "despaga" un pedido.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import hashlib
import hmac
import logging
import unicodedata

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger("payments")

REFERENCE_PREFIX = "familysday-"


def build_reference(order) -> str:
    return f"{REFERENCE_PREFIX}{order.id}"


def order_id_from_reference(reference):
    reference = str(reference or "")
    if not reference.startswith(REFERENCE_PREFIX):
        return int(reference) if reference.isdigit() else None
    suffix = reference[len(REFERENCE_PREFIX):]
    return int(suffix) if suffix.isdigit() else None


def callback_token(order, gateway: str) -> str:
    msg = f"{gateway}:{order.pk}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), msg, hashlib.sha256).hexdigest()[:40]


def valid_callback_token(order, gateway: str, token: str) -> bool:
    return bool(token) and hmac.compare_digest(callback_token(order, gateway), str(token))


def callback_url(order, gateway: str, route: str) -> str:
    return f"{settings.SITE_URL}{route}?pedido={order.pk}&t={callback_token(order, gateway)}"


def return_url(order) -> str:
    return f"{settings.SITE_URL}/carrito/confirmacion/{order.pk}/"


def plain(text, max_len=None):
    """Texto sin tildes ni caracteres raros (lo exigen Addi y Sistecredito)."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    text = " ".join(text.split())
    return text[:max_len] if max_len else text


def split_name(full_name):
    parts = plain(full_name).split()
    if not parts:
        return "Cliente", "Family's Day"
    if len(parts) == 1:
        return parts[0], parts[0]
    if len(parts) >= 4:
        return " ".join(parts[:2]), " ".join(parts[2:])
    return parts[0], " ".join(parts[1:])


def cellphone(phone):
    """Celular colombiano de 10 digitos (sin indicativo)."""
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if digits.startswith("57") and len(digits) == 12:
        digits = digits[2:]
    return digits[-10:]


def document_number(order):
    return "".join(ch for ch in str(order.customer_document or "") if ch.isalnum())


def mark_paid(order, gateway_reference="", detail=""):
    """Marca el pedido como pagado (idempotente; no baja estados posteriores al pago)."""
    from orders.models import Order

    if order.status not in (Order.STATUS_PENDING, Order.STATUS_FAILED):
        return False
    order.status = Order.STATUS_PAID
    order.paid_at = timezone.now()
    fields = ["status", "paid_at"]
    if gateway_reference:
        order.gateway_reference = str(gateway_reference)[:100]
        fields.append("gateway_reference")
    if detail:
        order.gateway_detail = str(detail)[:60]
        fields.append("gateway_detail")
    order.save(update_fields=fields)
    logger.info("Pedido %s pagado (%s)", order.pk, order.payment_method)
    return True


def mark_failed(order, gateway_reference="", detail=""):
    """Marca el pedido como rechazado solo si seguia pendiente."""
    from orders.models import Order

    if order.status != Order.STATUS_PENDING:
        return False
    order.status = Order.STATUS_FAILED
    fields = ["status"]
    if gateway_reference:
        order.gateway_reference = str(gateway_reference)[:100]
        fields.append("gateway_reference")
    if detail:
        order.gateway_detail = str(detail)[:60]
        fields.append("gateway_detail")
    order.save(update_fields=fields)
    logger.info("Pedido %s rechazado por %s (%s)", order.pk, order.payment_method, detail)
    return True


def note_detail(order, detail, gateway_reference=""):
    fields = []
    if detail:
        order.gateway_detail = str(detail)[:60]
        fields.append("gateway_detail")
    if gateway_reference and not order.gateway_reference:
        order.gateway_reference = str(gateway_reference)[:100]
        fields.append("gateway_reference")
    if fields:
        order.save(update_fields=fields)


def product_image_url(product, width=600):
    color = product.default_color
    if not color or not color.image:
        return ""
    try:
        return color.image.build_url(width=width, crop="limit", secure=True)
    except Exception:
        return getattr(color.image, "url", "") or ""
