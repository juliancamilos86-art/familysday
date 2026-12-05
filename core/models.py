"""
Contenido editable del sitio: configuracion general (portada, textos, datos de la
empresa), banners promocionales, tarjetas de ideas, suscriptores del boletin,
paginas informativas (politicas) y medios de pago.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from cloudinary.models import CloudinaryField
from django.db import models
from django.urls import reverse


class ConfiguracionSitio(models.Model):
    """Configuracion global editable desde el admin. Solo existe un registro."""

    # --- Logo ---
    logo = CloudinaryField(
        "Logo del Sitio", blank=True, null=True,
        help_text="PNG con fondo transparente. En el encabezado se muestra sobre una placa blanca.",
    )

    # --- Hero (se usa cuando no hay banners activos) ---
    hero_titulo = models.CharField("Título del Hero", max_length=200, default="Muebles que transforman tu hogar")
    hero_subtitulo = models.TextField(
        "Subtítulo del Hero", blank=True,
        default="Salas, comedores, camas y colchones fabricados con dedicación, con financiación y entrega a domicilio.",
    )
    hero_boton_texto = models.CharField("Texto del botón", max_length=50, default="Ver Catálogo")
    hero_boton_url = models.CharField("URL del botón", max_length=200, default="/catalogo/")

    # --- Franja de beneficios ---
    beneficio_1 = models.CharField("Beneficio 1", max_length=100, default="FABRICACIÓN PROPIA")
    beneficio_2 = models.CharField("Beneficio 2", max_length=100, default="ENTREGAS Y ACARREOS")
    beneficio_3 = models.CharField("Beneficio 3", max_length=100, default="FINANCIACIÓN EN CUOTAS")

    # --- Categorias ---
    categorias_titulo = models.CharField("Título de Categorías", max_length=100, default="Nuestras Categorías")
    categorias_subtitulo = models.TextField(
        "Subtítulo de Categorías", blank=True, default="Explora cada línea de muebles y encuentra la pieza ideal."
    )

    # --- Ofertas ---
    ofertas_titulo = models.CharField("Título de Ofertas", max_length=100, default="Ofertas Especiales")
    ofertas_subtitulo = models.TextField(
        "Subtítulo de Ofertas", blank=True, default="Aprovecha nuestros descuentos por tiempo limitado."
    )

    # --- Confianza (medios de pago) ---
    confianza_titulo = models.CharField("Título de Confianza", max_length=100, default="Compra con confianza")
    confianza_subtitulo = models.TextField(
        "Subtítulo de Confianza", blank=True, default="Aceptamos múltiples métodos de pago y financiación."
    )

    # --- Inspiracion ---
    inspiracion_titulo = models.CharField("Título de Inspiración", max_length=100, default="Inspírate")
    inspiracion_texto = models.TextField(
        "Texto de Inspiración", blank=True,
        default="Hogares reales con muebles Family's Day. Etiqueta tus fotos en Instagram para aparecer aquí.",
    )
    inspiracion_imagen_1 = CloudinaryField("Imagen Inspiración 1", blank=True, null=True)
    inspiracion_imagen_2 = CloudinaryField("Imagen Inspiración 2", blank=True, null=True)
    inspiracion_imagen_3 = CloudinaryField("Imagen Inspiración 3", blank=True, null=True)

    # --- Franja de anuncio superior ---
    anuncio_activo = models.BooleanField("Mostrar franja de anuncio", default=True)
    anuncio_texto = models.CharField(
        "Texto de la franja de anuncio", max_length=150,
        default="Entregas y acarreos en Madrid y toda Colombia · Paga en cuotas con Addi y Sistecrédito",
    )

    # --- Compras de alto volumen ---
    mayorista_titulo = models.CharField(
        "Titulo alto volumen", max_length=120, default="¿Compras al por mayor o para proyectos?"
    )
    mayorista_texto = models.TextField(
        "Texto alto volumen", blank=True,
        default="Hoteles, oficinas y constructoras: te cotizamos por volumen con entrega programada.",
    )
    mayorista_boton = models.CharField("Boton alto volumen", max_length=50, default="Cotizar por WhatsApp")

    # --- Llamado final ---
    cta_titulo = models.CharField("Titulo del llamado final", max_length=120, default="Renueva tu hogar hoy")
    cta_texto = models.TextField(
        "Texto del llamado final", blank=True,
        default="Escríbenos y un asesor te ayuda a elegir, con financiación y envío a toda Colombia.",
    )

    # --- Frase de confianza (bajo el hero) ---
    stats_texto = models.CharField(
        "Frase de confianza", max_length=160,
        default="Muebles con diseño, garantía y financiación para familias de toda Colombia",
    )

    # --- Recien llegados ---
    nuevos_titulo = models.CharField("Titulo de nuevos productos", max_length=100, default="Recién llegados")
    nuevos_subtitulo = models.TextField(
        "Subtitulo de nuevos productos", blank=True, default="Las últimas piezas de nuestro catálogo."
    )

    # --- Texto destacado ---
    testimonio_texto = models.TextField(
        "Texto destacado", blank=True,
        default="Cada pieza se elige pensando en tu hogar: diseño actual, buen precio y acompañamiento hasta la entrega.",
    )
    testimonio_autor = models.CharField(
        "Firma del texto destacado", max_length=80, blank=True, default="Family's Day Madrid"
    )
    testimonio_dato = models.CharField(
        "Dato opcional (ej: cantidad de clientes)", max_length=80, blank=True, default=""
    )

    # --- Tarjetas de ideas ---
    guias_titulo = models.CharField("Titulo de las guias", max_length=100, default="Ideas para armar tu hogar")

    # --- Ambientes (catalogo por espacios) ---
    ambientes_titulo = models.CharField(
        "Título de los ambientes", max_length=100, default="Compra el ambiente completo"
    )
    ambientes_subtitulo = models.CharField(
        "Subtítulo de los ambientes", max_length=200, blank=True,
        default="Toca los números para ver cada mueble o llévate el espacio entero.",
    )

    # --- Guia de medidas (ventana en la ficha de producto) ---
    guia_medidas = models.TextField(
        "Guía de medidas", blank=True,
        help_text="Texto libre o tabla simple (una fila por línea). Si lo dejas vacío, el enlace no se muestra.",
    )

    # --- Datos de la empresa (pie de pagina; se muestran solo si los llenas) ---
    empresa_razon_social = models.CharField("Razon social", max_length=150, blank=True)
    empresa_nit = models.CharField("NIT", max_length=30, blank=True)
    empresa_email = models.EmailField("Correo de contacto", blank=True)
    horario = models.CharField(
        "Horario de atención", max_length=120, blank=True,
        default="Lunes a sábado de 8:00 a. m. a 6:00 p. m.",
    )

    class Meta:
        verbose_name = "Configuración del Sitio"
        verbose_name_plural = "Configuración del Sitio"

    def __str__(self):
        return "Configuración General"


class BannerPromo(models.Model):
    """Bloque promocional grande del inicio (se muestran los 2 primeros activos)."""

    titulo = models.CharField("Titulo", max_length=120)
    texto = models.CharField("Texto", max_length=220, blank=True)
    imagen = CloudinaryField("Imagen", folder="familysday/promos", blank=True, null=True)
    boton_texto = models.CharField("Texto del boton", max_length=40, default="Ver colección")
    boton_url = models.CharField("Enlace del boton", max_length=200, default="/catalogo/")
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = "Banner promocional"
        verbose_name_plural = "Banners promocionales"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class TarjetaGuia(models.Model):
    """Tarjeta de 'ideas para armar tu hogar' (se muestran las 3 primeras activas)."""

    etiqueta = models.CharField("Etiqueta corta", max_length=40, blank=True)
    titulo = models.CharField("Titulo", max_length=100)
    enlace_texto = models.CharField("Texto del enlace", max_length=40, default="Ver más →")
    enlace_url = models.CharField("Enlace", max_length=200, default="/catalogo/")
    imagen = CloudinaryField("Imagen", folder="familysday/guias", blank=True, null=True)
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activa", default=True)

    class Meta:
        verbose_name = "Tarjeta de guia"
        verbose_name_plural = "Tarjetas de guia"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class Suscriptor(models.Model):
    """Correos recogidos por el formulario de boletin del pie."""

    email = models.EmailField("Correo", unique=True)
    creado = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = "Suscriptor"
        verbose_name_plural = "Suscriptores"
        ordering = ["-creado"]

    def __str__(self):
        return self.email


class PaginaInformativa(models.Model):
    """Paginas editables del pie: politicas, garantias, entregas, privacidad, etc."""

    titulo = models.CharField("Título", max_length=120)
    slug = models.SlugField("Slug (URL)", unique=True)
    contenido = models.TextField("Contenido", help_text="Un párrafo por cada línea en blanco.")
    activa = models.BooleanField("Activa", default=True)
    orden = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Página informativa"
        verbose_name_plural = "Páginas informativas"
        ordering = ["orden", "titulo"]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("core:pagina", args=[self.slug])


class MedioPago(models.Model):
    """Medio de pago que se muestra en la portada y en el pie (logo o nombre)."""

    nombre = models.CharField("Nombre", max_length=50)
    detalle = models.CharField("Detalle corto", max_length=60, blank=True, help_text="Ej: Paga en cuotas.")
    imagen = CloudinaryField(
        "Logo (opcional)", blank=True, null=True, folder="familysday/pagos",
        help_text="PNG o SVG con fondo transparente. Sin logo se muestra el nombre.",
    )
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = "Medio de pago"
        verbose_name_plural = "Medios de pago"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.nombre
