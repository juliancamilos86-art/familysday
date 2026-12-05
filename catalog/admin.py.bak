from django.contrib import admin

from .models import Banner, Category, Product, ProductColor, ProductGalleryImage, Review


class ProductGalleryInline(admin.TabularInline):
    model = ProductGalleryImage
    extra = 1


class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1
    fields = ("name", "hex_code", "image", "is_default", "order")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_on_offer", "offer_price", "is_active")
    list_filter = ("category", "is_active", "is_on_offer")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductColorInline]


@admin.register(ProductColor)
class ProductColorAdmin(admin.ModelAdmin):
    list_display = ("product", "name", "hex_code", "is_default")
    inlines = [ProductGalleryInline]


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "order")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "is_approved", "created_at")
    list_filter = ("is_approved", "rating")
    search_fields = ("product__name", "user__username", "comment")
    list_editable = ("is_approved",)
