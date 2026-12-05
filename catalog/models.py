"""
Catalogo de Family's Day: categorias, muebles, colores, medidas, galeria,
banners, resenas, promociones por fechas, ambientes y vitrina de la portada.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from decimal import ROUND_HALF_UP, Decimal

from cloudinary.models import CloudinaryField
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

PESO = Decimal("1")


def _redondear(valor):
    return Decimal(valor).quantize(PESO, rounding=ROUND_HALF_UP)


class Category(models.Model):
    """Linea de muebles: salas, comedores, camas, colchones, armarios..."""

    name = models.CharField("Nombre", max_length=80)
    slug = models.SlugField("Slug", unique=True)
    description = models.TextField("Descripcion", blank=True)
    order = models.PositiveIntegerField("Orden de aparicion", default=0)
    icon = CloudinaryField(
        "Imagen de la categoria", folder="familysday/categorias", blank=True, null=True,
        help_text="Foto horizontal del mueble en un ambiente (ideal 1600 x 1000 px).",
    )

    class Meta:
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:category_detail", args=[self.slug])


class Product(models.Model):
    """Un mueble del catalogo (ej: 'Sala modular Bruselas')."""

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="products", verbose_name="Categoria"
    )
    name = models.CharField("Nombre", max_length=140)
    slug = models.SlugField("Slug", unique=True)
    description = models.TextField("Descripcion", blank=True)
    price = models.DecimalField("Precio", max_digits=12, decimal_places=2)
    is_on_offer = models.BooleanField("En oferta", default=False)
    offer_price = models.DecimalField(
        "Precio de oferta", max_digits=12, decimal_places=2, null=True, blank=True
    )
    is_active = models.BooleanField("Activo", default=True)
    destacado = models.BooleanField(
        "Destacado en la portada", default=False,
        help_text="Aparece en la sección \"Favoritos de la casa\" de la portada.",
    )

    # Ficha tecnica: cada dato aparece en la pagina del mueble solo si lo llenas.
    material = models.CharField(
        "Material", max_length=160, blank=True,
        help_text="Ej: Estructura en madera inmunizada, tela antifluidos, espuma de alta densidad.",
    )
    dimensiones = models.CharField(
        "Dimensiones", max_length=160, blank=True,
        help_text="Ej: Alto 85 cm · Ancho 210 cm · Fondo 90 cm.",
    )
    garantia = models.CharField("Garantia", max_length=120, blank=True, help_text="Ej: 1 año en estructura.")
    tiempo_entrega = models.CharField(
        "Tiempo de entrega", max_length=120, blank=True,
        help_text="Ej: Fabricación y entrega en 8 a 12 días hábiles.",
    )
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:product_detail", args=[self.slug])

    # ---------------- precios ----------------
    @property
    def best_promotion(self):
        """Mejor promocion vigente (por fechas) que aplica a este mueble o a su categoria."""
        if not hasattr(self, "_best_promo"):
            now = timezone.now()
            self._best_promo = (
                Promotion.objects.filter(is_active=True, starts_at__lte=now, ends_at__gte=now)
                .filter(Q(products=self) | Q(categories=self.category_id))
                .distinct()
                .order_by("-percent")
                .first()
            )
        return self._best_promo

    @property
    def current_price(self):
        """El menor entre: precio normal, precio de oferta manual y precio con promocion."""
        candidates = [self.price]
        if self.is_on_offer and self.offer_price:
            candidates.append(self.offer_price)
        promo = self.best_promotion
        if promo:
            candidates.append(_redondear(self.price * (100 - promo.percent) / 100))
        return min(candidates)

    @property
    def has_discount(self):
        return self.current_price < self.price

    @property
    def discount_percent(self):
        if not self.has_discount:
            return 0
        return int(round((1 - self.current_price / self.price) * 100))

    def recargo_vigente(self, medida):
        """Valor adicional de una medida con el mismo descuento que tenga el mueble."""
        if not medida or not medida.recargo:
            return Decimal("0")
        if self.has_discount and self.price:
            return _redondear(medida.recargo * self.current_price / self.price)
        return _redondear(medida.recargo)

    def unit_price(self, medida=None):
        """Precio que se cobra por unidad, con la medida elegida y descuentos vigentes."""
        return self.current_price + self.recargo_vigente(medida)

    def list_price(self, medida=None):
        """Precio sin descuento, con la medida elegida (para mostrar el valor tachado)."""
        return self.price + (medida.recargo if medida else Decimal("0"))

    @property
    def precio_a_consultar(self):
        """Sin precio cargado (0): se cotiza con un asesor y no se puede agregar al carrito."""
        return not self.price or self.price <= 0

    @property
    def cuota_desde(self):
        """Valor aproximado de una cuota si se financia a 12 meses (solo informativo)."""
        return _redondear(self.current_price / 12)

    # ---------------- variantes ----------------
    @property
    def default_color(self):
        colors = list(self.colors.all())  # reutiliza el prefetch cuando existe
        return next((c for c in colors if c.is_default), colors[0] if colors else None)

    @property
    def has_medidas(self):
        return bool(list(self.medidas.all()))

    @property
    def ficha_tecnica(self):
        datos = [
            ("Material", self.material),
            ("Dimensiones", self.dimensiones),
            ("Garantía", self.garantia),
            ("Entrega", self.tiempo_entrega),
        ]
        return [(k, v) for k, v in datos if v]

    # ---------------- resenas ----------------
    @property
    def approved_reviews(self):
        return self.reviews.filter(is_approved=True)

    @property
    def average_rating(self):
        approved = list(self.approved_reviews)
        if not approved:
            return None
        return round(sum(r.rating for r in approved) / len(approved), 1)


class ProductColor(models.Model):
    """
    Color o acabado disponible de un mueble, con su propia foto. Al elegir el color
    en la ficha, el JS cambia la foto principal y la galeria (static/js/color-switch.js).
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="colors")
    name = models.CharField("Nombre del color", max_length=50)
    hex_code = models.CharField(
        "Codigo hex (para el circulo de color)", max_length=7, help_text="Ej: #1B2A4A"
    )
    image = CloudinaryField("Imagen", folder="familysday/productos")
    is_default = models.BooleanField("Color por defecto", default=False)
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Color de producto"
        verbose_name_plural = "Colores de producto"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class ProductMedida(models.Model):
    """
    Medida o presentacion de un mueble (Sencilla 1.00 x 1.90, Doble 1.40 x 1.90,
    3 puestos...). Puede costar mas que el precio base y marcarse como agotada.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="medidas")
    name = models.CharField(
        "Medida", max_length=40, help_text="Ej: Sencilla 1.00 x 1.90, Queen 1.60 x 1.90, 3 puestos."
    )
    recargo = models.DecimalField(
        "Valor adicional", max_digits=12, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
        help_text="Se suma al precio del mueble. Deja 0 si cuesta lo mismo. Los descuentos también lo cubren.",
    )
    is_available = models.BooleanField("Disponible", default=True)
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Medida"
        verbose_name_plural = "Medidas"
        ordering = ["order", "id"]
        unique_together = ("product", "name")

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class ProductGalleryImage(models.Model):
    """Fotos adicionales de un color especifico (detalles, texturas, otros angulos)."""

    color = models.ForeignKey(ProductColor, on_delete=models.CASCADE, related_name="gallery")
    image = CloudinaryField("Imagen", folder="familysday/galeria")
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Foto adicional"
        verbose_name_plural = "Fotos adicionales"

    def __str__(self):
        return f"Galeria de {self.color}"


class Banner(models.Model):
    """Banner principal de la portada (carrusel)."""

    title = models.CharField("Titulo", max_length=120)
    subtitle = models.CharField("Subtitulo", max_length=200, blank=True)
    etiqueta = models.CharField("Etiqueta (ej: MÁS VENDIDO, NUEVO)", max_length=30, blank=True, default="OFERTA")
    image = CloudinaryField("Imagen", folder="familysday/banners")
    imagen_revelar = CloudinaryField(
        "Imagen que se revela con el mouse (opcional)", folder="familysday/banners", blank=True, null=True,
        help_text="La misma foto con otro color o estilo del mueble: mismo encuadre y mismo tamaño. "
        "Al pasar el mouse por el banner se dibuja una estela que la deja ver.",
    )
    link_url = models.CharField("Enlace al hacer click", max_length=200, blank=True)
    is_active = models.BooleanField("Activo", default=True)
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Banner"
        verbose_name_plural = "Banners"
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class Review(models.Model):
    """Resena de un cliente registrado sobre un mueble, con calificacion de 1 a 5."""

    RATING_CHOICES = [(i, f"{i} estrella{'s' if i != 1 else ''}") for i in range(1, 6)]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="product_reviews"
    )
    rating = models.PositiveSmallIntegerField("Calificacion", choices=RATING_CHOICES, default=5)
    comment = models.TextField("Comentario")
    image = models.ImageField(upload_to="reviews/", blank=True, null=True, verbose_name="Imagen de la reseña")
    created_at = models.DateTimeField("Fecha", auto_now_add=True)
    is_approved = models.BooleanField(
        "Aprobado",
        default=True,
        help_text="Desmarca para ocultar un comentario del sitio publico sin borrarlo.",
    )

    class Meta:
        verbose_name = "Reseña"
        verbose_name_plural = "Reseñas"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Reseña de {self.user.username} en {self.product.name}"

    @property
    def stars(self):
        return "★" * self.rating + "☆" * (5 - self.rating)


class Promotion(models.Model):
    """
    Descuento por porcentaje con fechas de inicio y fin. Aplica a los muebles
    elegidos y/o a todos los de las categorias elegidas. Si un mueble cae en varias
    promociones vigentes, gana la de mayor porcentaje. El precio con descuento se
    usa tambien en el carrito y en el cobro.
    """

    name = models.CharField("Nombre de la promocion", max_length=120)
    percent = models.PositiveSmallIntegerField(
        "Descuento (%)", validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    products = models.ManyToManyField(
        Product, blank=True, related_name="promotions", verbose_name="Productos"
    )
    categories = models.ManyToManyField(
        Category,
        blank=True,
        related_name="promotions",
        verbose_name="Categorias completas",
        help_text="Todos los productos de estas categorias entran en la promocion.",
    )
    starts_at = models.DateTimeField("Inicio")
    ends_at = models.DateTimeField("Fin")
    is_active = models.BooleanField("Activa", default=True)
    show_countdown = models.BooleanField("Mostrar cuenta regresiva en el inicio", default=True)

    class Meta:
        verbose_name = "Promocion"
        verbose_name_plural = "Promociones"
        ordering = ["-starts_at"]

    def __str__(self):
        return f"{self.name} (-{self.percent}%)"

    def clean(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "La fecha de fin debe ser posterior al inicio."})

    @property
    def is_running(self):
        now = timezone.now()
        return self.is_active and self.starts_at <= now <= self.ends_at


def attach_promotions(products):
    """
    Calcula la mejor promocion vigente de TODOS los muebles con una sola consulta
    y la deja en cada instancia (la misma que usa Product.best_promotion).
    """
    products = list(products)
    now = timezone.now()
    promos = list(
        Promotion.objects.filter(is_active=True, starts_at__lte=now, ends_at__gte=now)
        .prefetch_related("products", "categories")
        .order_by("-percent")
    )
    reach = [({p.id for p in promo.products.all()}, {c.id for c in promo.categories.all()}) for promo in promos]
    for product in products:
        product._best_promo = next(
            (promo for promo, (pids, cids) in zip(promos, reach) if product.id in pids or product.category_id in cids),
            None,
        )
    return products


class Ambiente(models.Model):
    """
    Foto de un espacio decorado con muebles de la tienda (sala, comedor, alcoba...).
    Sobre la foto aparece un numero por cada mueble; el cliente puede ver cada uno
    o comprar el ambiente completo desde /catalogo/ambiente/<id>/.
    """

    title = models.CharField("Nombre del ambiente", max_length=120, help_text="Ej: Sala nórdica en gris.")
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, related_name="ambientes", null=True, blank=True,
        verbose_name="Categoría (opcional)",
    )
    description = models.CharField("Descripción corta", max_length=220, blank=True)
    image = CloudinaryField(
        "Foto del ambiente", folder="familysday/ambientes",
        help_text="Foto horizontal del espacio completo (ideal 1800 x 1200 px).",
    )
    is_active = models.BooleanField("Activo", default=True)
    order = models.PositiveIntegerField("Orden", default=0)
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        verbose_name = "Ambiente (foto con muebles)"
        verbose_name_plural = "Ambientes (fotos con muebles)"
        ordering = ["order", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("catalog:ambiente_detail", args=[self.pk])


class AmbienteItem(models.Model):
    """Un mueble que aparece en la foto del ambiente y la posicion de su numero (en %)."""

    ambiente = models.ForeignKey(Ambiente, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="ambiente_items", verbose_name="Mueble"
    )
    label = models.CharField("Etiqueta", max_length=40, blank=True, help_text="Ej: Sofá, Mesa de centro, Lámpara.")
    pos_x = models.DecimalField(
        "Horizontal (%)", max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    pos_y = models.DecimalField(
        "Vertical (%)", max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Mueble del ambiente"
        verbose_name_plural = "Muebles del ambiente"
        ordering = ["order", "id"]

    def __str__(self):
        return self.label or self.product.name


class Vitrina(models.Model):
    """
    Modelo de la portada: un mueble mostrado como en un maniqui. La foto A es el mueble
    solo (ej: la cama con su colchon) y la foto B, opcional, es el mismo mueble con el
    mismo encuadre "vestido" con sus accesorios (edredon, almohadas, cojines, mesas de
    noche, lampara). Al pasar el mouse se revela la foto B; con un clic se queda.
    Cada foto sale de un ambiente, donde se numeran las piezas.
    """

    ambiente_a = models.ForeignKey(
        Ambiente, on_delete=models.CASCADE, related_name="vitrinas_a", verbose_name="Foto A: el mueble solo",
        help_text="Ambiente con la foto del mueble principal sin accesorios (ej: la cama con su colchón), "
        "con su número puesto sobre el mueble.",
    )
    ambiente_b = models.ForeignKey(
        Ambiente, on_delete=models.SET_NULL, related_name="vitrinas_b", null=True, blank=True,
        verbose_name="Foto B: el mueble vestido (opcional)",
        help_text="El mismo mueble con el mismo encuadre, vestido con sus accesorios. Numera cada accesorio "
        "en ese ambiente. Si lo dejas vacío, el modelo se muestra solo con la foto A.",
    )
    titulo_a = models.CharField(
        "Título con la foto A", max_length=60, default="Cama lista para vestir",
        help_text="La primera palabra sale resaltada.",
    )
    titulo_b = models.CharField("Título con la foto B", max_length=60, default="Cama vestida para soñar")
    etiqueta_a = models.CharField("Nombre del botón A", max_length=40, blank=True, default="La cama sola")
    etiqueta_b = models.CharField("Nombre del botón B", max_length=40, blank=True, default="Con sus accesorios")
    descripcion_a = models.CharField("Descripción A", max_length=180, blank=True)
    descripcion_b = models.CharField("Descripción B", max_length=180, blank=True)
    is_active = models.BooleanField("Activo", default=True)
    order = models.PositiveIntegerField("Orden", default=0, help_text="Si hay varios activos, se muestra el de menor orden.")

    class Meta:
        verbose_name = "Modelo de la portada (cama vestida)"
        verbose_name_plural = "Modelos de la portada (cama vestida)"
        ordering = ["order", "-id"]

    def __str__(self):
        return f"{self.titulo_a} / {self.titulo_b}" if self.ambiente_b_id else self.titulo_a

    def clean(self):
        if self.ambiente_a_id and self.ambiente_a_id == self.ambiente_b_id:
            raise ValidationError("Elige dos ambientes distintos para la foto A y la foto B.")
