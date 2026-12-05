"""
Pedidos de Family's Day.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.conf import settings
from django.db import models

from catalog.models import Product, ProductColor, ProductMedida


class Order(models.Model):
    STATUS_PENDING = "PENDING"
    STATUS_PAID = "PAID"
    STATUS_PROCESSING = "PROCESS"
    STATUS_SHIPPED = "SHIPPED"
    STATUS_DELIVERED = "DELIVERED"
    STATUS_FAILED = "FAILED"
    STATUS_CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pendiente"),
        (STATUS_PAID, "Pagado"),
        (STATUS_PROCESSING, "En fabricación"),
        (STATUS_SHIPPED, "En camino"),
        (STATUS_DELIVERED, "Entregado"),
        (STATUS_FAILED, "Pago rechazado"),
        (STATUS_CANCELLED, "Cancelado"),
    ]

    METHOD_WOMPI = "WOMPI"
    METHOD_ADDI = "ADDI"
    METHOD_SISTECREDITO = "SISTECREDITO"
    METHOD_ASESOR = "ASESOR"
    METHOD_CHOICES = [
        (METHOD_WOMPI, "Tarjeta o PSE (Wompi)"),
        (METHOD_ADDI, "Addi"),
        (METHOD_SISTECREDITO, "Sistecrédito"),
        (METHOD_ASESOR, "Con un asesor (transferencia o contraentrega)"),
    ]

    DOC_CHOICES = [
        ("CC", "Cédula de ciudadanía"),
        ("CE", "Cédula de extranjería"),
        ("NIT", "NIT"),
        ("PP", "Pasaporte"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Cliente registrado",
    )
    customer_name = models.CharField("Nombre del cliente", max_length=150)
    customer_document_type = models.CharField("Tipo de documento", max_length=4, choices=DOC_CHOICES, default="CC")
    customer_document = models.CharField("Número de documento", max_length=20, blank=True)
    customer_phone = models.CharField("Telefono", max_length=20)
    customer_email = models.EmailField("Correo", blank=True)
    department = models.CharField("Departamento", max_length=60, blank=True)
    city = models.CharField("Ciudad o municipio", max_length=60, blank=True)
    address = models.CharField("Direccion de entrega", max_length=250)
    notes = models.CharField("Indicaciones de entrega", max_length=250, blank=True)
    payment_method = models.CharField("Metodo de pago", max_length=20, choices=METHOD_CHOICES)
    status = models.CharField("Estado", max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    wompi_transaction_id = models.CharField(max_length=100, blank=True)
    gateway_reference = models.CharField(
        "Referencia en la pasarela", max_length=100, blank=True,
        help_text="Id de la solicitud en Addi o de la transacción en Sistecrédito.",
    )
    gateway_detail = models.CharField("Último estado reportado por la pasarela", max_length=60, blank=True)
    paid_at = models.DateTimeField("Pagado el", null=True, blank=True)
    accepted_terms = models.BooleanField("Aceptó términos y tratamiento de datos", default=False)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Pedido #{self.pk} - {self.customer_name}"

    @property
    def is_paid(self):
        return self.status in (self.STATUS_PAID, self.STATUS_PROCESSING, self.STATUS_SHIPPED, self.STATUS_DELIVERED)

    @property
    def is_credit(self):
        return self.payment_method in (self.METHOD_ADDI, self.METHOD_SISTECREDITO)

    def recalculate_total(self):
        self.total = sum(item.subtotal for item in self.items.all())
        self.save(update_fields=["total"])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    color = models.ForeignKey(ProductColor, on_delete=models.PROTECT, null=True, blank=True)
    medida = models.ForeignKey(ProductMedida, on_delete=models.SET_NULL, null=True, blank=True)
    medida_nombre = models.CharField("Medida", max_length=40, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Mueble del pedido"
        verbose_name_plural = "Muebles del pedido"

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
