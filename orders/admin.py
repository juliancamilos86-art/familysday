from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "color", "quantity", "unit_price")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer_name", "payment_method", "status", "total", "created_at")
    list_filter = ("status", "payment_method")
    search_fields = ("customer_name", "customer_phone", "customer_email")
    inlines = [OrderItemInline]
