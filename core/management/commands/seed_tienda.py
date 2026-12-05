"""
Carga lo basico para que la tienda de muebles arranque con contenido: configuracion
del sitio, categorias, medios de pago y paginas legales (privacidad, cookies,
garantias, terminos, compra a credito y PQR). Es idempotente: no pisa nada de lo
que ya hayas editado en el panel. Tambien elimina la categoria de prueba
("prueba colores descruiccion y todo") si no tiene pedidos asociados.

    python manage.py seed_tienda

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.core.management.base import BaseCommand
from django.db.models import ProtectedError
from django.utils.text import slugify

from catalog.models import Category
from core.models import ConfiguracionSitio, MedioPago, PaginaInformativa

CATEGORIAS = ["Salas", "Comedores", "Alcobas", "Colchones", "Sofá camas", "Escritorios y oficina", "Decoración"]

GUIA_MEDIDAS = """Camas y colchones (ancho x largo)
Sencilla: 90 x 190 cm
Semidoble: 120 x 190 cm
Doble: 140 x 190 cm
Queen: 160 x 190 cm
King: 200 x 200 cm

Las medidas pueden variar unos centímetros según el modelo. Confírmalas en la ficha de cada mueble o con un asesor."""

PAGINAS = [
    (
        "Política de privacidad",
        "politica-de-privacidad",
        """Almacén de Muebles Family's Day (Madrid, Cundinamarca) es responsable del tratamiento de tus datos personales conforme a la Ley 1581 de 2012 y sus decretos reglamentarios.

Qué datos recogemos: nombre, documento de identidad (solo cuando pagas a cuotas), celular, correo, dirección de entrega y el historial de tus pedidos.

Para qué los usamos: procesar y entregar tus compras, gestionar pagos y créditos con Wompi, Addi y Sistecrédito, atender garantías y solicitudes, y enviarte novedades si te suscribes al boletín. No vendemos tus datos.

Tus derechos: puedes conocer, actualizar, rectificar y suprimir tus datos y revocar la autorización escribiendo al correo o al WhatsApp que aparecen en el pie de página.

Seguridad: no almacenamos números de tarjeta; los pagos con tarjeta o PSE se procesan directamente en la pasarela.""",
    ),
    (
        "Política de cookies",
        "politica-de-cookies",
        """Las cookies son pequeños archivos que el navegador guarda para que el sitio funcione y recuerde tus preferencias.

Cookies necesarias: mantienen tu sesión iniciada, guardan tu carrito, protegen los formularios y recuerdan tu ubicación de entrega y tu modo claro u oscuro.

Servicios de terceros: cargamos tipografías y librerías de proveedores externos y los pagos se procesan en las plataformas de Wompi, Addi y Sistecrédito, cada una con su propia política.

Analítica y publicidad: actualmente no usamos herramientas de analítica ni de publicidad. Si las activamos, solo se cargarán con tu consentimiento.

Puedes cambiar tu elección con el enlace "Configuración de cookies" del pie de página o borrar las cookies desde tu navegador.""",
    ),
    (
        "Garantías y cambios",
        "garantias",
        """Todos los muebles fabricados por Family's Day tienen garantía por defectos de fabricación. El tiempo exacto aparece en la ficha de cada mueble.

La garantía cubre: fallas de estructura, costuras, herrajes y mecanismos en uso normal.

La garantía no cubre: golpes, humedad, quemaduras, rasgaduras, manchas, mal uso o modificaciones hechas por terceros.

Cómo solicitarla: escríbenos por WhatsApp con tu número de pedido y fotos del problema. Un asesor te indicará la solución (reparación, reposición o devolución según el caso).

Retracto: en compras a distancia puedes ejercer el derecho de retracto dentro de los cinco días hábiles siguientes a la entrega, según el artículo 47 de la Ley 1480 de 2011. No aplica a muebles fabricados a la medida o con especificaciones personalizadas.""",
    ),
    (
        "Términos y condiciones",
        "terminos-y-condiciones",
        """Al comprar en este sitio aceptas estos términos. Los precios están expresados en pesos colombianos (COP) e incluyen IVA cuando aplica.

Pedidos: el pedido queda confirmado cuando el pago es aprobado o cuando un asesor lo confirma contigo. Podemos cancelar pedidos por agotamiento de inventario o error evidente de precio, devolviendo íntegramente lo pagado.

Fabricación y entrega: algunos muebles se fabrican bajo pedido; el tiempo estimado aparece en la ficha y se confirma al comprar. La entrega y el acarreo se coordinan contigo según la ciudad y las condiciones del lugar (escaleras, ascensor, acceso).

Promociones: son por tiempo limitado, no son acumulables y se aplican automáticamente en el carrito.

Contacto: para cualquier duda escríbenos por WhatsApp o al correo del pie de página.""",
    ),
    (
        "Compra a crédito",
        "compra-a-credito",
        """Puedes financiar tu mueble con Addi o Sistecrédito.

Cómo funciona: eliges tus muebles, seleccionas Addi o Sistecrédito en el pago final y completas tu solicitud en línea con tu documento de identidad. La respuesta suele llegar en minutos.

La aprobación, el cupo, las cuotas, los intereses y las condiciones los define cada entidad financiera; Family's Day no otorga el crédito. Los valores de cuota mostrados en el sitio son informativos.

Si el crédito no es aprobado puedes pagar con tarjeta, PSE o coordinar otra forma de pago con un asesor.""",
    ),
    (
        "Peticiones, quejas y reclamos (PQR)",
        "pqr",
        """Si tienes una petición, queja, reclamo o sugerencia, escríbenos por WhatsApp o al correo del pie de página indicando tu nombre, número de pedido y el detalle de tu solicitud.

Responderemos dentro de los quince días hábiles siguientes a su recepción. Si tu solicitud no se resuelve, puedes acudir a la Superintendencia de Industria y Comercio (www.sic.gov.co).""",
    ),
]

MEDIOS_PAGO = [
    ("Addi", "Paga en cuotas"),
    ("Sistecrédito", "Financia tu compra"),
    ("Wompi", "Tarjeta y PSE"),
    ("Pago con asesor", "Transferencia o contraentrega"),
]


class Command(BaseCommand):
    help = "Carga configuracion, categorias, medios de pago y paginas legales de Family's Day (idempotente)."

    def handle(self, *args, **options):
        config, creada = ConfiguracionSitio.objects.get_or_create(pk=1)
        if not config.guia_medidas:
            config.guia_medidas = GUIA_MEDIDAS
            config.save(update_fields=["guia_medidas"])
        self.stdout.write("Configuración del sitio: " + ("creada" if creada else "ya existía"))

        for orden, nombre in enumerate(CATEGORIAS):
            _, nueva = Category.objects.get_or_create(slug=slugify(nombre), defaults={"name": nombre, "order": orden})
            if nueva:
                self.stdout.write(f"Categoría creada: {nombre}")

        for orden, (nombre, detalle) in enumerate(MEDIOS_PAGO):
            MedioPago.objects.get_or_create(nombre=nombre, defaults={"detalle": detalle, "orden": orden})

        for orden, (titulo, slug, contenido) in enumerate(PAGINAS):
            _, nueva = PaginaInformativa.objects.get_or_create(
                slug=slug, defaults={"titulo": titulo, "contenido": contenido, "orden": orden, "activa": True}
            )
            if nueva:
                self.stdout.write(f"Página creada: {titulo}")

        # La categoria de prueba se elimina solo si no tiene pedidos que dependan de ella.
        for cat in Category.objects.filter(name__icontains="prueba colores"):
            try:
                for prod in cat.products.all():
                    prod.delete()
                cat.delete()
                self.stdout.write("Categoría de prueba eliminada.")
            except ProtectedError:
                self.stdout.write(self.style.WARNING(
                    "La categoría de prueba tiene pedidos asociados: desactívala desde el panel en lugar de borrarla."
                ))
        self.stdout.write(self.style.SUCCESS("Listo."))
