from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.conf import settings
import urllib.parse

from catalog.models import Product, ProductColor
from payments import wompi
from payments.addi import AddiGateway
from payments.sistecredito import SistecreditoGateway

from .cart import Cart
from .models import Order, OrderItem


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    color_id = request.POST.get("color_id")
    color = ProductColor.objects.filter(id=color_id).first() if color_id else None
    quantity = int(request.POST.get("quantity", 1))

    cart = Cart(request)
    cart.add(product=product, color=color, quantity=quantity)
    messages.success(request, f"{product.name} se agrego al carrito.")
    return redirect("orders:cart_detail")


@require_POST
def remove_from_cart(request, key):
    cart = Cart(request)
    cart.remove(key)
    return redirect("orders:cart_detail")


def cart_detail(request):
    cart = Cart(request)
    return render(request, "orders/cart.html", {"cart": cart})


@login_required
def checkout(request):
    """
    Solo clientes con cuenta pueden completar una compra. Si no ha iniciado
    sesion, @login_required lo manda a accounts:login con ?next= de vuelta
    aqui mismo, y despues de loguearse regresa directo a terminar su compra.
    """
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, "Tu carrito esta vacio.")
        return redirect("catalog:category_list")

    if request.method == "POST":
        order = Order.objects.create(
            user=request.user,
            customer_name=request.POST.get("customer_name") or request.user.get_full_name() or request.user.username,
            customer_phone=request.POST["customer_phone"],
            customer_email=request.POST.get("customer_email") or request.user.email,
            address=request.POST["address"],
            payment_method=request.POST["payment_method"],
            total=cart.get_total(),
        )
        for item in cart:
            OrderItem.objects.create(
                order=order,
                product=item["product"],
                color=item["color"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
            )

        # --- LÓGICA DE PAGOS ---
        if order.payment_method == "WOMPI":
            checkout_url = wompi.build_checkout_url(order)
            cart.clear()
            return redirect(checkout_url)

        elif order.payment_method == "ADDI":
            resultado = AddiGateway.crear_pago(order)
            cart.clear()
            if "error" in resultado:
                messages.error(request, resultado["error"])
                return redirect("orders:checkout")
            if "redirect_url" in resultado:
                return redirect(resultado["redirect_url"])
            return redirect("orders:order_confirmation", order_id=order.id)

        elif order.payment_method == "SISTECREDITO":
            resultado = SistecreditoGateway.crear_pago(order)
            cart.clear()
            if "error" in resultado:
                messages.error(request, resultado["error"])
                return redirect("orders:checkout")
            if "redirectUrl" in resultado:
                return redirect(resultado["redirectUrl"])
            return redirect("orders:order_confirmation", order_id=order.id)

        # --- LÓGICA DE WHATSAPP (Para cualquier método o si falla algo) ---
        cart.clear()
        
        whatsapp_number = getattr(settings, 'SITE_WHATSAPP_NUMBER', '573203407607')
        
        mensaje = "Hola Family's Day! Quiero confirmar mi pedido:\n\n"
        mensaje += f"*Pedido:* #{order.id}\n"
        mensaje += f"*Cliente:* {order.customer_name}\n"
        mensaje += f"*Teléfono:* {order.customer_phone}\n"
        mensaje += f"*Dirección:* {order.address}\n"
        mensaje += f"*Método de pago:* {order.payment_method}\n"
        mensaje += f"*Total:* ${order.total}\n\n"
        mensaje += "*Productos:*\n"
        
        for item in order.items.all():
            mensaje += f"- {item.quantity}x {item.product.name} (${item.unit_price})\n"
        
        mensaje += "\nPor favor, confírmenme la disponibilidad y el envío. ¡Gracias!"
        
        mensaje_encoded = urllib.parse.quote(mensaje)
        whatsapp_url = f"https://wa.me/{whatsapp_number}?text={mensaje_encoded}"
        
        return redirect(whatsapp_url)

    return render(request, "orders/checkout.html", {"cart": cart})


def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, "orders/confirmation.html", {"order": order})