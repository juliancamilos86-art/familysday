from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ReviewForm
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
    (static/js/color-switch.js), sin recargar la pagina. Tambien muestra
    las resenas aprobadas y el formulario para dejar una nueva (si el
    cliente esta logueado y aun no ha comentado este producto).
    """
    product = get_object_or_404(
        Product.objects.prefetch_related("colors__gallery", "reviews__user"), slug=slug, is_active=True
    )

    user_has_reviewed = (
        request.user.is_authenticated
        and product.reviews.filter(user=request.user).exists()
    )
    review_form = ReviewForm() if request.user.is_authenticated and not user_has_reviewed else None

    # NUEVO: Traer productos relacionados (misma categorÃ­a, excluyendo el actual)
    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(id=product.id).prefetch_related("colors")[:4]

    return render(
        request,
        "catalog/product_detail.html",
        {
            "product": product,
            "review_form": review_form,
            "user_has_reviewed": user_has_reviewed,
            "related_products": related_products, # <-- Enviamos los relacionados
        },
    )


@login_required
@require_POST
def add_review(request, slug):
    """Guarda la resena de un cliente logueado. Un cliente solo puede resenar una vez por producto."""
    product = get_object_or_404(Product, slug=slug, is_active=True)

    if product.reviews.filter(user=request.user).exists():
        messages.info(request, "Ya dejaste una reseÃ±a en este producto.")
        return redirect("catalog:product_detail", slug=slug)

    form = ReviewForm(request.POST, request.FILES)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.save()
        messages.success(request, "Â¡Gracias por tu reseÃ±a!")
    else:
        messages.error(request, "No se pudo guardar la reseÃ±a, revisa los datos.")

    return redirect("catalog:product_detail", slug=slug)