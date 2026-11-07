from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from orders.models import Order
from .addi import AddiGateway
from .sistecredito import SistecreditoGateway
import logging

logger = logging.getLogger(__name__)

@require_POST
def iniciar_pago_addi(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
    except Order.DoesNotExist:
        messages.error(request, "Pedido no encontrado.")
        return redirect("orders:cart_detail")

    resultado = AddiGateway.crear_pago(order)
    
    if "error" in resultado:
        messages.error(request, resultado["error"])
        return redirect("orders:checkout")
    
    # Redirigir a la URL de Addi (si el pago fue exitoso)
    if "redirect_url" in resultado:
        return redirect(resultado["redirect_url"])
    
    messages.error(request, "No se pudo redirigir a Addi.")
    return redirect("orders:checkout")

@require_POST
def iniciar_pago_sistecredito(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
    except Order.DoesNotExist:
        messages.error(request, "Pedido no encontrado.")
        return redirect("orders:cart_detail")

    resultado = SistecreditoGateway.crear_pago(order)
    
    if "error" in resultado:
        messages.error(request, resultado["error"])
        return redirect("orders:checkout")
    
    if "redirectUrl" in resultado:
        return redirect(resultado["redirectUrl"])
    
    messages.error(request, "No se pudo redirigir a Sistecrédito.")
    return redirect("orders:checkout")

def retorno_addi(request):
    # Aquí Addi redirige después del pago
    # Se debe validar el estado de la transacción con la API
    messages.success(request, "Recibimos tu solicitud con Addi. Te confirmaremos el estado del pedido por WhatsApp.")
    return redirect("core:home")

def retorno_sistecredito(request):
    messages.success(request, "Recibimos tu solicitud con Sistecrédito. Te confirmaremos el estado del pedido por WhatsApp.")
    return redirect("core:home")