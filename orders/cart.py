"""
Carrito de compras guardado en la sesion del navegador.

La sesion guarda solo ids y cantidades: el precio se recalcula en cada lectura
desde el mueble (Product.unit_price), asi las promociones, su inicio y su fin se
reflejan en el carrito y en el cobro sin precios viejos. Cada linea se identifica
por mueble + color + medida.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from decimal import Decimal

from catalog.models import Product, ProductColor, ProductMedida

SESSION_KEY = "cart"
MAX_POR_LINEA = 10


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(SESSION_KEY)
        if not isinstance(cart, dict):
            cart = self.session[SESSION_KEY] = {}
        self.cart = cart
        self._lines = None

    @staticmethod
    def line_key(product, color=None, medida=None):
        return f"{product.id}-{color.id if color else 0}-{medida.id if medida else 0}"

    def add(self, product: Product, color: ProductColor = None, medida: ProductMedida = None, quantity: int = 1):
        key = self.line_key(product, color, medida)
        if key in self.cart:
            self.cart[key]["quantity"] = min(MAX_POR_LINEA, self.cart[key]["quantity"] + quantity)
        else:
            self.cart[key] = {
                "product_id": product.id,
                "color_id": color.id if color else None,
                "medida_id": medida.id if medida else None,
                "quantity": min(MAX_POR_LINEA, max(1, quantity)),
            }
        self.save()

    def update(self, key: str, quantity: int):
        if key in self.cart:
            if quantity <= 0:
                del self.cart[key]
            else:
                self.cart[key]["quantity"] = min(MAX_POR_LINEA, quantity)
            self.save()

    def remove(self, key: str):
        if key in self.cart:
            del self.cart[key]
            self.save()

    def save(self):
        self.session[SESSION_KEY] = self.cart
        self.session.modified = True
        self._lines = None

    def clear(self):
        self.cart = {}
        self.session[SESSION_KEY] = {}
        self.session.modified = True
        self._lines = None

    def lines(self):
        """Lineas validas del carrito (se calculan una vez por peticion)."""
        if self._lines is not None:
            return self._lines
        from catalog.models import attach_promotions

        items = list(self.cart.values())
        products = {
            p.id: p
            for p in attach_promotions(
                Product.objects.filter(id__in=[i["product_id"] for i in items], is_active=True)
                .select_related("category")
                .prefetch_related("colors")
            )
        }
        colors = ProductColor.objects.filter(id__in=[i["color_id"] for i in items if i.get("color_id")]).in_bulk()
        medidas = ProductMedida.objects.filter(id__in=[i["medida_id"] for i in items if i.get("medida_id")]).in_bulk()

        lines = []
        for key, item in self.cart.items():
            product = products.get(item.get("product_id"))
            if product is None or product.precio_a_consultar:  # borrado, desactivado o sin precio: se ignora
                continue
            medida = medidas.get(item.get("medida_id")) if item.get("medida_id") else None
            color = colors.get(item.get("color_id")) if item.get("color_id") else None
            quantity = int(item.get("quantity", 1))
            unit_price = product.unit_price(medida)
            lines.append(
                {
                    "key": key,
                    "product": product,
                    "color": color,
                    "medida": medida,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "list_price": product.list_price(medida),
                    "subtotal": unit_price * quantity,
                    "image": (color or product.default_color),
                }
            )
        self._lines = lines
        return lines

    def __iter__(self):
        return iter(self.lines())

    def __len__(self):
        return sum(int(item.get("quantity", 0)) for item in self.cart.values())

    def get_total(self) -> Decimal:
        return sum((line["subtotal"] for line in self.lines()), Decimal("0"))

    def get_savings(self) -> Decimal:
        return sum(((line["list_price"] - line["unit_price"]) * line["quantity"] for line in self.lines()), Decimal("0"))
