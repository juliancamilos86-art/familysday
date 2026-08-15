from django.shortcuts import get_object_or_404, render

from .models import Category, Product


def category_list(request):
    """Listado de todas las categorias (usado tambien en el menu de navegacion)."""
    categories = Category.objects.all()
    return render(request, "catalog/category_list.html", {"categories": categories})


def category_detail(request, slug):
    """Landing page por categoria: muestra todos los productos activos de esa categoria."""
    category = get_object_or_404(Category, slug=slug)
    products = category.products.filter(is_active=True).prefetch_related("colors")
    return render(
        request,
        "catalog/category_detail.html",
        {"category": category, "products": products},
    )


def product_detail(request, slug):
    """
    Ficha de producto. Trae todos los colores con sus imagenes; el cambio de
    imagen al seleccionar color se resuelve en el navegador con JS
    (static/js/color-switch.js), sin recargar la pagina.
    """
    product = get_object_or_404(
        Product.objects.prefetch_related("colors__gallery"), slug=slug, is_active=True
    )
    return render(request, "catalog/product_detail.html", {"product": product})
