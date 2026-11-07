"""
Carrito de compras simple guardado en la sesion del navegador.
La sesion guarda solo ids y cantidades: el precio se recalcula en cada lectura
desde el producto (Product.current_price), asi las promociones, su inicio y su
fin se reflejan en el carrito y en el cobro sin precios viejos.
"""

from decimal import Decimal

from catalog.models import Product, ProductColor

SESSION_KEY = "cart"


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(SESSION_KEY)
        if cart is None:
            cart = self.session[SESSION_KEY] = {}
        self.cart = cart

    def add(self, product: Product, color: ProductColor = None, quantity: int = 1):
        key = f"{product.id}-{color.id if color else 0}"
        if key in self.cart:
            self.cart[key]["quantity"] += quantity
        else:
            self.cart[key] = {
                "product_id": product.id,
                "color_id": color.id if color else None,
                "quantity": quantity,
            }
        self.save()

    def remove(self, key: str):
        if key in self.cart:
            del self.cart[key]
            self.save()

    def save(self):
        self.session[SESSION_KEY] = self.cart
        self.session.modified = True

    def clear(self):
        self.session[SESSION_KEY] = {}
        self.session.modified = True

    def __iter__(self):
        product_ids = [item["product_id"] for item in self.cart.values()]
        products = Product.objects.filter(id__in=product_ids).in_bulk()
        color_ids = [item["color_id"] for item in self.cart.values() if item.get("color_id")]
        colors = ProductColor.objects.filter(id__in=color_ids).in_bulk()

        for key, item in self.cart.items():
            product = products.get(item["product_id"])
            if product is None:  # producto borrado: se ignora
                continue
            data = item.copy()
            data["key"] = key
            data["product"] = product
            data["color"] = colors.get(item["color_id"]) if item.get("color_id") else None
            data["unit_price"] = product.current_price
            data["subtotal"] = data["unit_price"] * item["quantity"]
            yield data

    def __len__(self):
        return sum(item["quantity"] for item in self.cart.values())

    def get_total(self) -> Decimal:
        return sum((item["subtotal"] for item in self), Decimal("0"))
