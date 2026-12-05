from django.conf import settings
from django.db import models
from django.urls import reverse
from cloudinary.models import CloudinaryField


class Category(models.Model):
    """Categoria de producto: salas, comedores, camas, colchones, armarios..."""

    name = models.CharField("Nombre", max_length=80)
    slug = models.SlugField("Slug", unique=True)
    description = models.TextField("Descripcion", blank=True)
    order = models.PositiveIntegerField("Orden de aparicion", default=0)
    icon = CloudinaryField("Icono", blank=True, null=True)

    class Meta:
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:category_detail", args=[self.slug])


class Product(models.Model):
    """Un producto del catalogo (ej: 'Sala modular Bruselas')."""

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
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:product_detail", args=[self.slug])

    @property
    def current_price(self):
        if self.is_on_offer and self.offer_price:
            return self.offer_price
        return self.price

    @property
    def default_color(self):
        return self.colors.filter(is_default=True).first() or self.colors.first()

    @property
    def average_rating(self):
        approved = self.reviews.filter(is_approved=True)
        if not approved:
            return None
        return round(sum(r.rating for r in approved) / approved.count(), 1)

    @property
    def approved_reviews(self):
        return self.reviews.filter(is_approved=True)


class ProductColor(models.Model):
    """
    Cada color disponible de un producto, con su propia imagen.
    Al seleccionar el color en la ficha de producto, el JS cambia la
    imagen mostrada por la de este registro (ver static/js/color-switch.js).
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="colors")
    name = models.CharField("Nombre del color", max_length=50)
    hex_code = models.CharField(
        "Codigo hex (para el swatch)", max_length=7, help_text="Ej: #1B2A4A"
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


class ProductGalleryImage(models.Model):
    """Imagenes adicionales de un color especifico (galeria secundaria)."""

    color = models.ForeignKey(ProductColor, on_delete=models.CASCADE, related_name="gallery")
    image = CloudinaryField("Imagen", folder="familysday/galeria")
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Galeria de {self.color}"


class Banner(models.Model):
    """Banner de oferta llamativo mostrado en el home."""

    title = models.CharField("Titulo", max_length=120)
    subtitle = models.CharField("Subtitulo", max_length=200, blank=True)
    image = CloudinaryField("Imagen", folder="familysday/banners")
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
    """
    Comentario/resena de un cliente sobre un producto, con calificacion
    de 1 a 5 estrellas. Solo usuarios autenticados (clientes registrados
    via la app accounts) pueden dejar una resena, y solo una por producto.
    """

    RATING_CHOICES = [(i, f"{i} estrella{'s' if i != 1 else ''}") for i in range(1, 6)]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="product_reviews"
    )
    rating = models.PositiveSmallIntegerField("Calificacion", choices=RATING_CHOICES, default=5)
    comment = models.TextField("Comentario")
    image = models.ImageField(upload_to='reviews/', blank=True, null=True, verbose_name='Imagen de la reseña')
    created_at = models.DateTimeField("Fecha", auto_now_add=True)
    is_approved = models.BooleanField(
        "Aprobado",
        default=True,
        help_text="Desmarca para ocultar un comentario del sitio publico sin borrarlo.",
    )

    class Meta:
        verbose_name = "ReseÃ±a"
        verbose_name_plural = "ReseÃ±as"
        ordering = ["-created_at"]
        unique_together = ("product", "user")

    def __str__(self):
        return f"ReseÃ±a de {self.user.username} en {self.product.name}"

    @property
    def stars(self):
        return "â­" * self.rating
