"""
Vistas del catalogo: categorias, buscador, ficha del mueble, resenas y ambientes
(foto de un espacio con un numero sobre cada mueble y compra del ambiente completo).

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.templatetags.shop import cdn

from .forms import ReviewForm
from .models import Ambiente, AmbienteItem, Category, Product, Promotion, attach_promotions

ORDENES = {
    "nuevos": ("-created_at", "Más nuevos"),
    "precio_asc": ("price", "Precio: menor a mayor"),
    "precio_desc": ("-price", "Precio: mayor a menor"),
    "nombre": ("name", "Nombre A-Z"),
}
POR_PAGINA = 24  # multiplo de 2, 3, 4 y 6: las filas siempre quedan completas


def _paginar(request, queryset):
    orden = request.GET.get("orden", "nuevos")
    if orden not in ORDENES:
        orden = "nuevos"
    queryset = queryset.order_by(ORDENES[orden][0], "id")
    page = Paginator(queryset, POR_PAGINA).get_page(request.GET.get("page"))
    page.object_list = attach_promotions(page.object_list)
    params = request.GET.copy()
    params.pop("page", None)
    return page, orden, params.urlencode()


# ---------------------------------------------------------------------------
# Ambientes
# ---------------------------------------------------------------------------
def _pct(valor):
    return f"{float(valor):.2f}"


def ambientes_activos(pk=None):
    """Ambientes activos con sus muebles, colores, medidas y promociones precargados."""
    muebles = (
        AmbienteItem.objects.filter(product__is_active=True)
        .select_related("product__category")
        .prefetch_related("product__colors", "product__medidas")
    )
    qs = Ambiente.objects.filter(is_active=True).select_related("category").prefetch_related(
        Prefetch("items", queryset=muebles)
    )
    if pk is not None:
        qs = qs.filter(pk=pk)
    ambientes = list(qs)
    attach_promotions([it.product for amb in ambientes for it in amb.items.all()])
    return ambientes


def armar_ambiente(ambiente):
    """Numeros del ambiente con su posicion, lado de la etiqueta y largo de la linea."""
    puntos, libres = [], 0
    validos = [it for it in ambiente.items.all() if it.product.default_color]
    for k, it in enumerate(validos, start=1):
        if it.pos_x is not None and it.pos_y is not None:
            x, y = float(it.pos_x), float(it.pos_y)
        else:  # sin ubicar todavia: columna ordenada a la derecha de la foto
            x, y = 88, min(90, 14 + 14 * libres)
            libres += 1
        if x < 45:
            lado = "izq"
        elif x > 55:
            lado = "der"
        else:
            lado = "der" if k % 2 else "izq"
        ancho = (97 - x) if lado == "der" else (x - 3)
        puntos.append(
            {
                "n": f"{k:02d}", "p": it.product, "item": it, "label": it.label or it.product.category.name,
                "x": _pct(x), "y": _pct(y), "lado": lado, "w": _pct(max(min(ancho, 22), 6)),
            }
        )
    return puntos


def escenas_ambientes():
    """Una escena por ambiente activo: foto, numeros, recibo y total. Se usa en /catalogo/ y en la portada."""
    escenas = []
    for k, amb in enumerate(ambientes_activos(), start=1):
        puntos = armar_ambiente(amb)
        if not puntos:
            continue
        escenas.append(
            {
                "titulo": amb.title,
                "slug": f"ambiente-{amb.pk}",
                "url": amb.get_absolute_url(),
                "ambiente": amb,
                "descripcion": amb.description,
                "puntos": puntos,
                "hero": amb.image,
                "ticket": puntos[:8],
                "total": sum((t["p"].current_price for t in puntos), Decimal("0")),
                "count": len(puntos),
            }
        )
    return escenas


def _categorias_con_resumen():
    """Categorias con cantidad de muebles activos, precio desde y foto de portada."""
    categorias = list(Category.objects.annotate(n=Count("products", filter=Q(products__is_active=True))))
    productos = attach_promotions(
        Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors")
    )
    por_cat = {}
    for p in productos:
        por_cat.setdefault(p.category_id, []).append(p)
    for c in categorias:
        items = por_cat.get(c.id, [])
        c.desde = min((p.current_price for p in items if not p.precio_a_consultar), default=None)
        con_foto = next((p for p in items if p.default_color), None)
        c.portada = c.icon if c.icon else (con_foto.default_color.image if con_foto else None)
    return categorias


def category_list(request):
    return render(
        request,
        "catalog/category_list.html",
        {"categories": _categorias_con_resumen(), "escenas": escenas_ambientes()},
    )


def product_search(request):
    """Buscador y listado de todos los muebles, con orden y paginacion."""
    q = (request.GET.get("q") or "").strip()[:80]
    productos = Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors__gallery")
    if q:
        productos = productos.filter(
            Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q) | Q(material__icontains=q)
        )
    promocion = None
    promo_id = request.GET.get("promo", "")
    if promo_id.isdigit():
        ahora = timezone.now()
        promocion = Promotion.objects.filter(
            pk=int(promo_id), is_active=True, starts_at__lte=ahora, ends_at__gte=ahora
        ).first()
        if promocion:
            productos = productos.filter(
                Q(promotions=promocion) | Q(category__promotions=promocion)
            ).distinct()
    page, orden, query_string = _paginar(request, productos)
    return render(
        request,
        "catalog/product_search.html",
        {"q": q, "page": page, "orden": orden, "ordenes": ORDENES, "query_string": query_string,
         "todas_categorias": Category.objects.all(), "promocion": promocion},
    )


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = category.products.filter(is_active=True).select_related("category").prefetch_related("colors__gallery")
    page, orden, query_string = _paginar(request, products)
    ambientes = [e for e in escenas_ambientes() if e["ambiente"].category_id == category.id][:2]
    return render(
        request,
        "catalog/category_detail.html",
        {"category": category, "page": page, "orden": orden, "ordenes": ORDENES, "query_string": query_string,
         "todas_categorias": Category.objects.all(), "ambientes_cat": ambientes},
    )


def product_detail(request, slug):
    """
    Ficha del mueble: colores (con foto y galeria), medidas (con su valor), ficha
    tecnica, ambientes donde aparece, relacionados y resenas.
    """
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("colors__gallery", "medidas", "reviews__user"),
        slug=slug,
        is_active=True,
    )
    attach_promotions([product])

    colores = list(product.colors.all())
    default_color = next((c for c in colores if c.is_default), colores[0] if colores else None)
    galerias = {str(c.id): [cdn(c.image, "w_1400")] + [cdn(g.image, "w_1400") for g in c.gallery.all()] for c in colores}

    medidas = []
    for m in product.medidas.all():
        m.extra = product.recargo_vigente(m)
        m.precio = product.unit_price(m)
        m.precio_lista = product.list_price(m)
        medidas.append(m)
    precios_medida = {str(m.pk): {"precio": int(m.precio), "lista": int(m.precio_lista)} for m in medidas}

    reviews = [r for r in product.reviews.all() if r.is_approved]
    rating = round(sum(r.rating for r in reviews) / len(reviews), 1) if reviews else None

    related = attach_promotions(
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(id=product.id)
        .select_related("category")
        .prefetch_related("colors")[:4]
    )
    ambientes = list(
        Ambiente.objects.filter(is_active=True, items__product=product).distinct()[:3]
    )

    return render(
        request,
        "catalog/product_detail.html",
        {
            "product": product,
            "colores": colores,
            "default_color": default_color,
            "galerias": galerias,
            "medidas": medidas,
            "precios_medida": precios_medida,
            "reviews": reviews,
            "rating": rating,
            "review_form": ReviewForm() if request.user.is_authenticated else None,
            "related_products": related,
            "ambientes_producto": ambientes,
        },
    )


@login_required
@require_POST
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    form = ReviewForm(request.POST, request.FILES)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.save()
        messages.success(request, "¡Gracias por tu reseña!")
    else:
        messages.error(request, "No se pudo guardar la reseña, revisa los datos.")
    return redirect(product.get_absolute_url() + "#resenas")


def ambiente_detail(request, pk):
    """Ambiente completo: el cliente quita lo que no quiera, elige color y medida y compra todo."""
    ambientes = ambientes_activos(pk)
    if not ambientes:
        raise Http404("Ambiente no encontrado")
    ambiente = ambientes[0]
    puntos = armar_ambiente(ambiente)
    muebles = []
    for pt in puntos:
        p = pt["p"]
        medidas = list(p.medidas.all())
        muebles.append(
            dict(
                pt, item_id=pt["item"].pk, colores=list(p.colors.all()), color_def=p.default_color,
                medidas=[{"m": m, "precio": int(p.unit_price(m))} for m in medidas], valor=int(p.current_price),
            )
        )
    escena = {"titulo": ambiente.title, "ambiente": ambiente, "puntos": puntos, "hero": ambiente.image}
    return render(
        request,
        "catalog/ambiente_detail.html",
        {
            "ambiente": ambiente, "e": escena, "muebles": muebles,
            "total": sum((m["p"].current_price for m in muebles), Decimal("0")),
            "otros": [a for a in ambientes_activos() if a.pk != ambiente.pk][:3],
        },
    )


@require_POST
def ambiente_add_to_cart(request, pk):
    """Agrega al carrito los muebles que el cliente dejo marcados (todos o ninguno)."""
    from orders.cart import Cart

    ambiente = get_object_or_404(Ambiente, pk=pk, is_active=True)
    volver = redirect("catalog:ambiente_detail", pk=ambiente.pk)
    ids = [i for i in request.POST.getlist("incluir") if i.isdigit()]
    items = list(
        ambiente.items.filter(pk__in=ids, product__is_active=True)
        .select_related("product")
        .prefetch_related("product__colors", "product__medidas")
    )
    if not items:
        messages.error(request, "Deja al menos un mueble marcado para agregar al carrito.")
        return volver
    elegidos, faltan, cotizar = [], [], []
    for it in items:
        p = it.product
        if p.precio_a_consultar:
            cotizar.append(p.name)
            continue
        color_id = request.POST.get(f"color_{it.pk}", "")
        color = next((c for c in p.colors.all() if str(c.pk) == color_id), None) or p.default_color
        medidas = list(p.medidas.all())
        medida = None
        if medidas:
            medida_id = request.POST.get(f"medida_{it.pk}", "")
            medida = next((m for m in medidas if str(m.pk) == medida_id), None)
            if medida is None or not medida.is_available:
                faltan.append(p.name)
                continue
        elegidos.append((p, color, medida))
    if faltan:
        messages.error(request, "Elige una medida disponible para: " + ", ".join(faltan) + ".")
        return volver
    if not elegidos:
        messages.info(request, "Estos muebles se cotizan con un asesor: " + ", ".join(cotizar) + ". Escríbenos por WhatsApp.")
        return volver
    if cotizar:
        messages.info(request, "Se cotizan con un asesor y no se agregaron: " + ", ".join(cotizar) + ".")
    carrito = Cart(request)
    for p, color, medida in elegidos:
        carrito.add(product=p, color=color, medida=medida, quantity=1)
    total = len(elegidos)
    messages.success(request, f"Agregamos el ambiente a tu carrito ({total} mueble{'s' if total != 1 else ''}).")
    return redirect("orders:cart_detail")
