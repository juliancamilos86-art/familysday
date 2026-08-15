from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Product, ProductColor
from payments import wompi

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


def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, "Tu carrito esta vacio.")
        return redirect("catalog:category_list")

    if request.method == "POST":
        order = Order.objects.create(
            customer_name=request.POST["customer_name"],
            customer_phone=request.POST["customer_phone"],
            customer_email=request.POST.get("customer_email", ""),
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

        if order.payment_method == "WOMPI":
            checkout_url = wompi.build_checkout_url(order)
            cart.clear()
            return redirect(checkout_url)

        # Sistecredito / Addi: se maneja como solicitud manual de credito,
        # el asesor comercial contacta al cliente (ver payments/sistecredito.py).
        cart.clear()
        return redirect("orders:order_confirmation", order_id=order.id)

    return render(request, "orders/checkout.html", {"cart": cart})


def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, "orders/confirmation.html", {"order": order})
