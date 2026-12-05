"""
Carrito, pago y confirmacion de pedidos.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import logging
import urllib.parse

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Product
from core.colombia import DEPARTAMENTOS
from payments import addi, sistecredito, wompi

from .cart import MAX_POR_LINEA, Cart
from .models import Order, OrderItem

logger = logging.getLogger("orders")


def _int(value, default=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product.objects.prefetch_related("colors", "medidas"), id=product_id, is_active=True
    )

    if product.precio_a_consultar:
        messages.info(request, f"{product.name} se cotiza con un asesor. Escríbenos por WhatsApp y te damos el precio.")
        return redirect(product.get_absolute_url())

    colores = list(product.colors.all())
    color = None
    if colores:
        color_id = request.POST.get("color_id", "")
        color = next((c for c in colores if str(c.pk) == color_id), None) or product.default_color

    medidas = list(product.medidas.all())
    medida = None
    if medidas:
        medida_id = request.POST.get("medida_id", "")
        medida = next((m for m in medidas if str(m.pk) == medida_id), None)
        if medida is None:
            messages.error(request, "Elige una medida antes de agregar al carrito.")
            return redirect(product.get_absolute_url() + "#comprar")
        if not medida.is_available:
            messages.error(request, f"La medida {medida.name} está agotada por ahora.")
            return redirect(product.get_absolute_url() + "#comprar")

    quantity = max(1, min(MAX_POR_LINEA, _int(request.POST.get("quantity"), 1)))
    Cart(request).add(product=product, color=color, medida=medida, quantity=quantity)
    messages.success(request, f"{product.name} se agregó al carrito.")
    if request.POST.get("next") == "checkout":
        return redirect("orders:checkout")
    return redirect("orders:cart_detail")


@require_POST
def update_cart(request, key):
    Cart(request).update(key, max(0, min(MAX_POR_LINEA, _int(request.POST.get("quantity"), 1))))
    return redirect("orders:cart_detail")


@require_POST
def remove_from_cart(request, key):
    Cart(request).remove(key)
    messages.info(request, "Quitamos el mueble de tu carrito.")
    return redirect("orders:cart_detail")


def cart_detail(request):
    return render(request, "orders/cart.html", {"cart": Cart(request)})


def whatsapp_url(order):
    """Enlace de WhatsApp con el resumen del pedido (None si no hay numero configurado)."""
    numero = settings.SITE_WHATSAPP_NUMBER
    if not numero:
        return None
    total = f"${int(order.total):,}".replace(",", ".")
    lineas = [
        f"Hola {settings.SITE_SHORT_NAME}! Quiero confirmar mi pedido:",
        "",
        f"*Pedido:* #{order.id}",
        f"*Cliente:* {order.customer_name}",
        f"*Teléfono:* {order.customer_phone}",
        f"*Entrega:* {order.address}" + (f", {order.city}" if order.city else "") + (f" ({order.department})" if order.department else ""),
        f"*Método de pago:* {order.get_payment_method_display()}",
        f"*Total:* {total}",
        "",
        "*Muebles:*",
    ]
    for item in order.items.select_related("product", "color"):
        extra = ", ".join(x for x in (item.color.name if item.color else "", item.medida_nombre) if x)
        lineas.append(f"- {item.quantity}x {item.product.name}" + (f" ({extra})" if extra else ""))
    if order.notes:
        lineas += ["", f"*Indicaciones:* {order.notes}"]
    lineas += ["", "Quedo atento a la confirmación de disponibilidad y entrega. ¡Gracias!"]
    return f"https://wa.me/{numero}?text={urllib.parse.quote(chr(10).join(lineas))}"


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")) or ""


def _start_payment(request, order):
    """Devuelve la URL externa de la pasarela, o None si se continua con un asesor."""
    try:
        if order.payment_method == Order.METHOD_WOMPI and wompi.is_configured():
            return wompi.build_checkout_url(order)
        if order.payment_method == Order.METHOD_ADDI and addi.is_configured():
            return addi.create_application(order)
        if order.payment_method == Order.METHOD_SISTECREDITO and sistecredito.is_configured():
            url, tx_id = sistecredito.create_payment(order, _client_ip(request))
            if tx_id:
                order.gateway_reference = tx_id[:100]
                order.save(update_fields=["gateway_reference"])
            return url
    except Exception as exc:  # la pasarela fallo: el pedido NO se pierde, sigue con asesor
        logger.exception("No se pudo iniciar el pago del pedido %s: %s", order.id, exc)
        order.gateway_detail = "No se pudo iniciar el pago en línea"
        order.save(update_fields=["gateway_detail"])
    return None


def _payment_options():
    return [
        {
            "value": Order.METHOD_ADDI, "title": "Addi", "subtitle": "Paga a cuotas, aprobación en minutos",
            "online": addi.is_configured(), "credito": True,
        },
        {
            "value": Order.METHOD_SISTECREDITO, "title": "Sistecrédito", "subtitle": "Financia tu compra con tu cupo",
            "online": sistecredito.is_configured(), "credito": True,
        },
        {
            "value": Order.METHOD_WOMPI, "title": "Tarjeta o PSE", "subtitle": "Pago seguro con Wompi",
            "online": wompi.is_configured(), "credito": False,
        },
        {
            "value": Order.METHOD_ASESOR, "title": "Con un asesor", "subtitle": "Transferencia o pago contraentrega",
            "online": False, "credito": False,
        },
    ]


@login_required
def checkout(request):
    """Solo clientes con cuenta pueden completar una compra (@login_required trae de vuelta aqui)."""
    cart = Cart(request)
    lines = cart.lines()
    if not lines:
        messages.info(request, "Tu carrito está vacío.")
        return redirect("catalog:category_list")

    ubicacion = request.session.get("ubicacion") or {}
    context = {
        "cart": cart,
        "departamentos": DEPARTAMENTOS,
        "opciones_pago": _payment_options(),
        "doc_choices": Order.DOC_CHOICES,
        "post": {
            "customer_name": request.user.get_full_name() or request.user.username,
            "customer_email": request.user.email,
            "department": ubicacion.get("departamento", ""),
            "city": ubicacion.get("ciudad", ""),
            "customer_document_type": "CC",
        },
    }

    if request.method != "POST":
        last = request.user.orders.order_by("-created_at").first()
        if last:  # se rellena con los datos del ultimo pedido del cliente
            context["post"].update(
                {
                    "customer_name": last.customer_name,
                    "customer_phone": last.customer_phone,
                    "customer_email": last.customer_email or request.user.email,
                    "customer_document_type": last.customer_document_type,
                    "customer_document": last.customer_document,
                    "department": context["post"]["department"] or last.department,
                    "city": context["post"]["city"] or last.city,
                    "address": last.address,
                }
            )
        return render(request, "orders/checkout.html", context)

    data = {k: (request.POST.get(k) or "").strip() for k in (
        "customer_name", "customer_document_type", "customer_document", "customer_phone", "customer_email",
        "department", "city", "address", "notes", "payment_method",
    )}
    context["post"] = data
    metodo = data["payment_method"]
    digitos_tel = "".join(ch for ch in data["customer_phone"] if ch.isdigit())

    errores = []
    if not data["customer_name"]:
        errores.append("Escribe tu nombre completo.")
    if len(digitos_tel) < 7:
        errores.append("Escribe un teléfono válido (ojalá tu celular con WhatsApp).")
    if not data["address"] or not data["city"]:
        errores.append("Completa tu ciudad y tu dirección de entrega.")
    if data["department"] and data["department"] not in DEPARTAMENTOS:
        errores.append("Elige un departamento de la lista.")
    if metodo not in dict(Order.METHOD_CHOICES):
        errores.append("Elige un método de pago.")
    if metodo in (Order.METHOD_ADDI, Order.METHOD_SISTECREDITO):
        if not data["customer_document"]:
            errores.append("Para pagar a cuotas necesitamos tu número de documento.")
        if not data["customer_email"]:
            errores.append("Para pagar a cuotas necesitamos tu correo.")
    if data["customer_document_type"] not in dict(Order.DOC_CHOICES):
        data["customer_document_type"] = "CC"
    if not request.POST.get("accept_terms"):
        errores.append("Debes aceptar los términos y el tratamiento de datos para continuar.")
    if errores:
        for e in errores:
            messages.error(request, e)
        return render(request, "orders/checkout.html", context, status=400)

    with transaction.atomic():
        order = Order.objects.create(
            user=request.user,
            customer_name=data["customer_name"][:150],
            customer_document_type=data["customer_document_type"],
            customer_document=data["customer_document"][:20],
            customer_phone=data["customer_phone"][:20],
            customer_email=(data["customer_email"] or request.user.email)[:254],
            department=data["department"][:60],
            city=data["city"][:60],
            address=data["address"][:250],
            notes=data["notes"][:250],
            payment_method=metodo,
            accepted_terms=True,
            total=cart.get_total(),
        )
        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    product=line["product"],
                    color=line["color"],
                    medida=line["medida"],
                    medida_nombre=line["medida"].name if line["medida"] else "",
                    quantity=line["quantity"],
                    unit_price=line["unit_price"],
                )
                for line in lines
            ]
        )

    if order.department and order.city:
        request.session["ubicacion"] = {"departamento": order.department, "ciudad": order.city}
    gateway_url = _start_payment(request, order)
    cart.clear()
    if gateway_url:
        return redirect(gateway_url)

    if metodo != Order.METHOD_ASESOR:
        messages.info(
            request,
            "Registramos tu pedido. Un asesor te ayudará a completar el pago por WhatsApp.",
        )
    wa = whatsapp_url(order)
    if wa:
        return redirect(wa)
    return redirect("orders:order_confirmation", order_id=order.id)


@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items__product__colors", "items__color"), id=order_id)
    if order.user_id != request.user.id and not request.user.is_staff:
        raise Http404
    return render(
        request,
        "orders/confirmation.html",
        {"order": order, "whatsapp_url": whatsapp_url(order)},
    )
