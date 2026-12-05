"""
Administracion de pedidos.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.contrib import admin
from django.utils.html import format_html

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ("product", "color", "medida_nombre", "quantity", "unit_price", "subtotal_cop")
    readonly_fields = fields
    can_delete = False

    @admin.display(description="Subtotal")
    def subtotal_cop(self, obj):
        return f"${int(obj.subtotal):,}".replace(",", ".") if obj.pk else "-"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer_name", "customer_phone", "city", "metodo", "estado", "status", "total_cop", "created_at")
    list_display_links = ("id", "customer_name")
    list_filter = ("status", "payment_method", "department", "created_at")
    list_editable = ("status",)
    search_fields = ("id", "customer_name", "customer_phone", "customer_email", "customer_document", "gateway_reference")
    date_hierarchy = "created_at"
    readonly_fields = (
        "user", "total", "created_at", "accepted_terms", "wompi_transaction_id",
        "gateway_reference", "gateway_detail", "paid_at", "whatsapp_cliente",
    )
    fieldsets = (
        ("Cliente", {"fields": ("user", "customer_name", ("customer_document_type", "customer_document"), "customer_phone", "whatsapp_cliente", "customer_email")}),
        ("Entrega", {"fields": (("department", "city"), "address", "notes")}),
        ("Pago", {"fields": ("payment_method", "status", "total", "paid_at", "wompi_transaction_id", "gateway_reference", "gateway_detail", "accepted_terms", "created_at")}),
    )
    inlines = [OrderItemInline]

    @admin.display(description="Total", ordering="total")
    def total_cop(self, obj):
        return f"${int(obj.total):,}".replace(",", ".")

    @admin.display(description="Método", ordering="payment_method")
    def metodo(self, obj):
        return {"WOMPI": "Wompi", "ADDI": "Addi", "SISTECREDITO": "Sistecrédito", "ASESOR": "Asesor"}.get(obj.payment_method, obj.payment_method)

    @admin.display(description="")
    def estado(self, obj):
        colores = {
            "PENDING": "#C99404", "PAID": "#1E7E34", "PROCESS": "#1D3A6E", "SHIPPED": "#1D3A6E",
            "DELIVERED": "#1E7E34", "FAILED": "#B3261E", "CANCELLED": "#6B7280",
        }
        return format_html(
            '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{}" title="{}"></span>',
            colores.get(obj.status, "#6B7280"), obj.get_status_display(),
        )

    @admin.display(description="WhatsApp del cliente")
    def whatsapp_cliente(self, obj):
        digitos = "".join(ch for ch in obj.customer_phone or "" if ch.isdigit())
        if len(digitos) == 10:
            digitos = "57" + digitos
        if not digitos:
            return "-"
        return format_html('<a href="https://wa.me/{}" target="_blank" rel="noopener">Escribir al cliente</a>', digitos)
