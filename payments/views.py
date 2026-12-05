"""
Avisos (webhooks) de las pasarelas. Son el UNICO punto que marca un pedido como
pagado o rechazado; la redireccion del navegador nunca cambia el estado.

- Wompi: evento firmado con WOMPI_EVENTS_SECRET.
- Addi y Sistecredito: la URL del aviso lleva un token HMAC propio del pedido
  (payments.common.callback_token); ademas se valida el monto.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import json
import logging

from django.contrib import messages
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from orders.models import Order

from . import addi, sistecredito, wompi
from .common import mark_failed, mark_paid, note_detail, order_id_from_reference, valid_callback_token

logger = logging.getLogger("payments")

WOMPI_ESTADOS_FALLIDOS = {"DECLINED", "ERROR", "VOIDED"}
MAX_BODY = 64 * 1024


def _json(request):
    if len(request.body or b"") > MAX_BODY:
        return None
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


@csrf_exempt
@require_POST
def wompi_events(request):
    """Evento transaction.updated de Wompi."""
    event = _json(request)
    if event is None:
        return HttpResponseBadRequest("JSON invalido")

    if not wompi.verify_event_signature(event):
        logger.warning("Evento de Wompi con firma invalida")
        return HttpResponse(status=403)

    if event.get("event") != "transaction.updated":
        return HttpResponse(status=200)

    tx = (event.get("data") or {}).get("transaction") or {}
    order_id = order_id_from_reference(tx.get("reference"))
    order = Order.objects.filter(id=order_id).first() if order_id else None
    if order is None:
        return HttpResponse(status=200)

    if wompi.amount_in_cents(order) != tx.get("amount_in_cents"):
        logger.error("Monto no coincide en pedido %s (evento %s)", order.id, tx.get("amount_in_cents"))
        return HttpResponse(status=200)

    estado = tx.get("status")
    tx_id = str(tx.get("id", ""))[:100]
    if tx_id and order.wompi_transaction_id != tx_id:
        order.wompi_transaction_id = tx_id
        order.save(update_fields=["wompi_transaction_id"])
    if estado == "APPROVED":
        mark_paid(order, detail="APPROVED")
    elif estado in WOMPI_ESTADOS_FALLIDOS:
        mark_failed(order, detail=estado)
    return HttpResponse(status=200)


def _order_for_callback(request, gateway):
    pk = request.GET.get("pedido", "")
    order = Order.objects.filter(pk=int(pk)).first() if pk.isdigit() else None
    if order is None or not valid_callback_token(order, gateway, request.GET.get("t", "")):
        return None
    return order


@csrf_exempt
@require_POST
def addi_callback(request):
    """Resultado de la solicitud de credito en Addi."""
    data = _json(request)
    if data is None:
        return HttpResponseBadRequest("JSON invalido")
    order = _order_for_callback(request, addi.GATEWAY)
    if order is None or order.payment_method != Order.METHOD_ADDI:
        logger.warning("Aviso de Addi rechazado (token o pedido invalido)")
        return HttpResponse(status=403)
    if order_id_from_reference(data.get("orderId")) not in (None, order.pk):
        logger.warning("Aviso de Addi con orderId distinto al pedido %s", order.pk)
        return HttpResponse(status=403)

    estado = str(data.get("status") or "").upper()
    application_id = data.get("applicationId") or ""
    aprobado = data.get("approvedAmount") or data.get("totalAmount")
    if estado in addi.ESTADOS_APROBADOS:
        try:
            monto_ok = aprobado is None or int(float(aprobado)) >= int(order.total)
        except (TypeError, ValueError):
            monto_ok = False
        if monto_ok:
            mark_paid(order, application_id, estado)
        else:
            logger.error("Addi aprobo %s pero el pedido %s vale %s", aprobado, order.pk, order.total)
            note_detail(order, f"APROBADO PARCIAL {aprobado}", application_id)
    elif estado in addi.ESTADOS_RECHAZADOS:
        mark_failed(order, application_id, estado)
    else:
        note_detail(order, estado, application_id)
    # Addi espera de vuelta el mismo cuerpo que envio.
    return JsonResponse(data, status=200)


@csrf_exempt
@require_POST
def sistecredito_callback(request):
    """Confirmacion de la transaccion de Sistecredito (Credinet Pay)."""
    data = _json(request)
    if data is None:
        return HttpResponseBadRequest("JSON invalido")
    order = _order_for_callback(request, sistecredito.GATEWAY)
    if order is None or order.payment_method != Order.METHOD_SISTECREDITO:
        logger.warning("Aviso de Sistecredito rechazado (token o pedido invalido)")
        return HttpResponse(status=403)

    aviso = sistecredito.parse_notification(data)
    if aviso["invoice"] and order_id_from_reference(aviso["invoice"]) != order.pk:
        logger.warning("Aviso de Sistecredito con factura distinta al pedido %s", order.pk)
        return HttpResponse(status=403)

    estado = aviso["status"].upper()
    if estado in sistecredito.ESTADOS_APROBADOS:
        try:
            monto_ok = aviso["value"] is None or int(float(aviso["value"])) == int(order.total)
        except (TypeError, ValueError):
            monto_ok = False
        if monto_ok:
            mark_paid(order, aviso["transaction_id"], estado)
        else:
            logger.error("Monto de Sistecredito %s no coincide con el pedido %s", aviso["value"], order.pk)
            note_detail(order, "MONTO NO COINCIDE", aviso["transaction_id"])
    elif estado in sistecredito.ESTADOS_RECHAZADOS:
        mark_failed(order, aviso["transaction_id"], estado)
    else:
        note_detail(order, estado, aviso["transaction_id"])
    return JsonResponse({"received": True}, status=200)


def retorno_legacy(request):
    """Rutas de retorno de la version anterior: llevan al historial de pedidos."""
    messages.info(request, "Recibimos tu solicitud. Te confirmaremos el estado del pedido.")
    if request.user.is_authenticated:
        return redirect("accounts:orders")
    return redirect("core:home")
