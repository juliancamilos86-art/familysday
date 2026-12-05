"""
Integracion con Sistecredito (Credinet Pay).

Flujo:
  1. POST {SISTECREDITO_BASE_URL}/create con el pedido, el cliente y las URL de
     retorno (urlResponse) y de confirmacion (urlConfirmation).
  2. Credinet responde data.paymentMethodResponse.paymentRedirectUrl: alli el
     cliente solicita y aprueba el credito.
  3. Credinet confirma el resultado por POST a la URL de confirmacion con
     data.transactionStatus = Approved | Pending | Rejected | Cancelled | Failed.

Cabeceras exigidas: SCLocation, SCOrigen (Staging/Production), country,
Ocp-Apim-Subscription-Key, ApplicationKey y ApplicationToken. Las tres llaves las
entrega Sistecredito al firmar el convenio.

En pruebas (SISTECREDITO_SANDBOX=True) se envia sandbox.isActive = true y la
transaccion se aprueba sola, para verificar el flujo completo.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import logging

import requests
from django.conf import settings

from .common import build_reference, callback_url, cellphone, document_number, plain, return_url, split_name

logger = logging.getLogger("payments")

GATEWAY = "sistecredito"
CALLBACK_ROUTE = "/pagos/sistecredito/aviso/"

ESTADOS_APROBADOS = {"APPROVED"}
ESTADOS_RECHAZADOS = {"REJECTED", "CANCELLED", "CANCELED", "FAILED", "EXPIRED"}

PAYMENT_METHOD_CREDIT = 2  # financiacion Sistecredito


class SistecreditoError(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.SISTECREDITO_API_KEY and settings.SISTECREDITO_APP_KEY and settings.SISTECREDITO_APP_TOKEN)


def headers() -> dict:
    return {
        "SCLocation": "0,0",
        "SCOrigen": "Staging" if settings.SISTECREDITO_SANDBOX else "Production",
        "country": "CO",
        "Ocp-Apim-Subscription-Key": settings.SISTECREDITO_API_KEY,
        "ApplicationKey": settings.SISTECREDITO_APP_KEY,
        "ApplicationToken": settings.SISTECREDITO_APP_TOKEN,
        "Content-Type": "application/json",
    }


def build_payload(order, client_ip="") -> dict:
    first_name, last_name = split_name(order.customer_name)
    city = plain(order.city or "Madrid", 50)
    city = "".join(ch for ch in city if ch.isalnum() or ch == " ").strip() or "Madrid"
    if city.lower().startswith("bogota"):
        city = "Bogota"
    return {
        "invoice": build_reference(order),
        "description": plain(f"Compra Family's Day pedido {order.pk}", 100),
        "paymentMethod": {"paymentMethodId": PAYMENT_METHOD_CREDIT, "bankCode": 1, "userType": 0},
        "currency": "COP",
        "value": int(order.total),
        "tax": 0,
        "taxBase": 0,
        "sandbox": {"isActive": bool(settings.SISTECREDITO_SANDBOX), "status": "Approved"},
        "urlResponse": return_url(order),
        "urlConfirmation": callback_url(order, GATEWAY, CALLBACK_ROUTE),
        "methodConfirmation": "POST",
        "client": {
            "docType": order.customer_document_type if order.customer_document_type in ("CC", "CE", "NIT", "PP") else "CC",
            "document": document_number(order),
            "name": first_name[:50],
            "lastName": last_name[:50],
            "email": (order.customer_email or "").strip().lower(),
            "indCountry": "57",
            "phone": cellphone(order.customer_phone),
            "country": "CO",
            "city": city,
            "address": plain(order.address, 100) or "Direccion",
            "ipAddress": client_ip or "127.0.0.1",
        },
    }


def create_payment(order, client_ip=""):
    """Crea la transaccion y devuelve (url_de_pago, id_transaccion)."""
    if not is_configured():
        raise SistecreditoError(
            "Sistecrédito no está configurado (faltan SISTECREDITO_API_KEY / APP_KEY / APP_TOKEN)."
        )
    response = requests.post(
        f"{settings.SISTECREDITO_BASE_URL}/create",
        json=build_payload(order, client_ip),
        headers=headers(),
        timeout=settings.PAYMENTS_TIMEOUT,
    )
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not (200 <= response.status_code < 300):
        raise SistecreditoError(f"Sistecrédito respondió {response.status_code}: {response.text[:300]}")
    body = data.get("data") if isinstance(data.get("data"), dict) else data
    url = ((body.get("paymentMethodResponse") or {}).get("paymentRedirectUrl")) or body.get("paymentRedirectUrl")
    if not url:
        raise SistecreditoError(f"Sistecrédito no devolvió la URL de pago: {response.text[:300]}")
    return url, str(body.get("_id") or body.get("id") or body.get("transactionId") or "")


def parse_notification(payload: dict) -> dict:
    """Normaliza el aviso de Credinet (acepta el cuerpo con o sin la llave 'data')."""
    body = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    return {
        "transaction_id": str(body.get("_id") or body.get("id") or body.get("transactionId") or ""),
        "invoice": str(body.get("invoice") or ""),
        "status": str(body.get("transactionStatus") or body.get("status") or "").strip(),
        "value": body.get("value"),
    }
