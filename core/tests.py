"""
Pruebas de la tienda de muebles Family's Day: portada, catalogo, promociones,
medidas, carrito, checkout, pagos (Wompi, Addi, Sistecredito), ambientes y paginas legales.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

import hashlib
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import (
    Ambiente, AmbienteItem, Category, Product, ProductColor, ProductMedida, Promotion, Vitrina, attach_promotions,
)
from core.models import ConfiguracionSitio, PaginaInformativa
from orders.models import Order, OrderItem
from payments import common, wompi

HOST = {"HTTP_HOST": "localhost"}


def hacer_mueble(nombre="Sofá Milán", precio="1800000", medidas=(("2 puestos", "-300000"), ("3 puestos", "0")), colores=2):
    cat, _ = Category.objects.get_or_create(slug="salas", defaults={"name": "Salas"})
    p = Product.objects.create(
        category=cat, name=nombre, slug=nombre.lower().replace(" ", "-").replace("á", "a"),
        description="Sofá cómodo.", price=Decimal(precio), material="Madera inmunizada", garantia="1 año",
    )
    for i in range(colores):
        ProductColor.objects.create(product=p, name=f"Color{i}", hex_code="#222222", image=f"img{i}", is_default=(i == 0))
    for i, (n, r) in enumerate(medidas):
        ProductMedida.objects.create(product=p, name=n, recargo=Decimal(r), order=i)
    return p


def promo(porcentaje=20, productos=(), categorias=(), dias=3, **kw):
    ahora = timezone.now()
    pr = Promotion.objects.create(
        name=kw.pop("name", f"Promo {porcentaje}"), percent=porcentaje,
        starts_at=ahora - timedelta(days=1), ends_at=ahora + timedelta(days=dias), **kw,
    )
    pr.products.set(productos)
    pr.categories.set(categorias)
    return pr


class PortadaTests(TestCase):
    def test_portada_vacia_carga_y_habla_de_muebles(self):
        r = self.client.get("/", **HOST)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Family")
        self.assertContains(r, "Muebles que transforman tu hogar")
        self.assertNotContains(r, "prenda")
        self.assertNotContains(r, "`n")

    def test_portada_incluye_boton_animado_de_tema(self):
        r = self.client.get("/", **HOST)
        self.assertContains(r, "data-tema-toggle")
        self.assertContains(r, "tema-pixel.js")
        self.assertContains(r, 'data-theme="light"')

    def test_seccion_de_promociones_aparece_con_porcentaje(self):
        p = hacer_mueble()
        ProductColor.objects.filter(product=p).update(image="familysday/x")
        promo(25, productos=[p], name="Semana del hogar")
        r = self.client.get("/", **HOST)
        self.assertContains(r, "promos-band")
        self.assertContains(r, "Semana del hogar")
        self.assertContains(r, "-25%")

    def test_promocion_vencida_no_aparece(self):
        p = hacer_mueble()
        ahora = timezone.now()
        pr = Promotion.objects.create(name="Vieja", percent=30, starts_at=ahora - timedelta(days=9), ends_at=ahora - timedelta(days=2))
        pr.products.set([p])
        self.assertNotContains(self.client.get("/", **HOST), "promos-band")

    def test_sin_categoria_de_prueba_tras_semilla(self):
        call_command("seed_tienda", verbosity=0)
        self.assertFalse(Category.objects.filter(name__icontains="prueba").exists())
        self.assertTrue(Category.objects.filter(slug="salas").exists())


class PromocionesPreciosTests(TestCase):
    def test_gana_el_mayor_descuento(self):
        p = hacer_mueble(precio="1000000")
        promo(10, productos=[p])
        promo(30, productos=[p])
        attach_promotions([p])
        self.assertEqual(p.current_price, Decimal("700000"))
        self.assertEqual(p.discount_percent, 30)

    def test_promocion_por_categoria(self):
        p = hacer_mueble(precio="1000000")
        promo(20, categorias=[p.category])
        attach_promotions([p])
        self.assertEqual(p.current_price, Decimal("800000"))

    def test_recargo_de_medida_tambien_se_descuenta(self):
        p = hacer_mueble(precio="1000000", medidas=(("Grande", "200000"),))
        promo(50, productos=[p])
        attach_promotions([p])
        m = p.medidas.first()
        self.assertEqual(p.unit_price(m), Decimal("600000"))
        self.assertEqual(p.list_price(m), Decimal("1200000"))

    def test_busqueda_filtra_por_promocion(self):
        a = hacer_mueble("Sofá Milán", precio="1000000")
        b = hacer_mueble("Mesa Roma", precio="900000", medidas=())
        pr = promo(15, productos=[a])
        r = self.client.get(reverse("catalog:product_search") + f"?promo={pr.pk}", **HOST)
        self.assertContains(r, "Sofá Milán")
        self.assertNotContains(r, "Mesa Roma")


class CatalogoTests(TestCase):
    def test_ficha_muestra_medidas_ficha_tecnica_y_cuotas(self):
        p = hacer_mueble()
        r = self.client.get(p.get_absolute_url(), **HOST)
        self.assertContains(r, "2 puestos")
        self.assertContains(r, "Madera inmunizada")
        self.assertContains(r, "precios-medida")
        self.assertContains(r, "12 cuotas")
        self.assertNotContains(r, "talla")

    def test_catalogo_y_categoria_cargan(self):
        p = hacer_mueble()
        self.assertEqual(self.client.get(reverse("catalog:category_list"), **HOST).status_code, 200)
        self.assertContains(self.client.get(p.category.get_absolute_url(), **HOST), p.name)

    def test_ambiente_completo_carga_y_compra(self):
        p = hacer_mueble(medidas=())
        amb = Ambiente.objects.create(title="Sala moderna", image="familysday/sala", is_active=True)
        it = AmbienteItem.objects.create(ambiente=amb, product=p, pos_x=40, pos_y=50)
        r = self.client.get(amb.get_absolute_url(), **HOST)
        self.assertContains(r, "Sala moderna")
        r = self.client.post(reverse("catalog:ambiente_add_to_cart", args=[amb.pk]), {"incluir": [it.pk]}, **HOST)
        self.assertRedirects(r, reverse("orders:cart_detail"), fetch_redirect_response=False)
        self.assertContains(self.client.get(reverse("orders:cart_detail"), **HOST), p.name)


class CarritoTests(TestCase):
    def test_exige_medida_cuando_el_mueble_las_tiene(self):
        p = hacer_mueble()
        self.client.post(reverse("orders:add_to_cart", args=[p.id]), {"color_id": p.default_color.id}, **HOST)
        self.assertNotContains(self.client.get(reverse("orders:cart_detail"), **HOST), "Resumen de compra")

    def test_agrega_con_medida_y_calcula_total(self):
        p = hacer_mueble(precio="1800000")
        m = p.medidas.get(name="2 puestos")
        self.client.post(reverse("orders:add_to_cart", args=[p.id]), {"color_id": p.default_color.id, "medida_id": m.id, "quantity": 2}, **HOST)
        r = self.client.get(reverse("orders:cart_detail"), **HOST)
        self.assertContains(r, "2 puestos")
        self.assertContains(r, "$3.000.000")

    def test_medida_agotada_no_se_agrega(self):
        p = hacer_mueble()
        m = p.medidas.first()
        m.is_available = False
        m.save()
        self.client.post(reverse("orders:add_to_cart", args=[p.id]), {"medida_id": m.id}, **HOST)
        self.assertNotContains(self.client.get(reverse("orders:cart_detail"), **HOST), "Resumen de compra")

    def test_promocion_se_aplica_en_el_carrito(self):
        p = hacer_mueble(precio="1000000", medidas=())
        promo(20, productos=[p])
        self.client.post(reverse("orders:add_to_cart", args=[p.id]), {"color_id": p.default_color.id}, **HOST)
        self.assertContains(self.client.get(reverse("orders:cart_detail"), **HOST), "$800.000")


@override_settings(SITE_WHATSAPP_NUMBER="573001112233", WOMPI_PUBLIC_KEY="", WOMPI_INTEGRITY_SECRET="")
class CheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("cli", "c@x.co", "pass12345")
        self.p = hacer_mueble(medidas=())
        self.client.post(reverse("orders:add_to_cart", args=[self.p.id]), {"color_id": self.p.default_color.id}, **HOST)

    def datos(self, **extra):
        d = {
            "customer_name": "Ana Pérez", "customer_phone": "3001234567", "customer_email": "ana@x.co",
            "customer_document_type": "CC", "customer_document": "123456", "department": "Cundinamarca",
            "city": "Madrid", "address": "Calle 1 # 2-3", "payment_method": "ASESOR", "accept_terms": "on",
        }
        d.update(extra)
        return d

    def test_checkout_exige_sesion(self):
        r = self.client.get(reverse("orders:checkout"), **HOST)
        self.assertEqual(r.status_code, 302)
        self.assertIn("entrar", r["Location"])

    def test_pedido_con_asesor_se_crea_y_vacia_el_carrito(self):
        self.client.login(username="cli", password="pass12345")
        r = self.client.post(reverse("orders:checkout"), self.datos(), **HOST)
        self.assertEqual(r.status_code, 302)
        o = Order.objects.get()
        self.assertEqual(o.total, Decimal("1800000"))
        self.assertEqual(OrderItem.objects.filter(order=o).count(), 1)
        self.assertNotContains(self.client.get(reverse("orders:cart_detail"), **HOST), "Resumen de compra")

    def test_credito_exige_documento_y_correo(self):
        self.client.login(username="cli", password="pass12345")
        r = self.client.post(reverse("orders:checkout"), self.datos(payment_method="ADDI", customer_document=""), **HOST)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_exige_aceptar_terminos(self):
        self.client.login(username="cli", password="pass12345")
        d = self.datos()
        d.pop("accept_terms")
        self.assertEqual(self.client.post(reverse("orders:checkout"), d, **HOST).status_code, 400)

    def test_ignora_el_precio_que_envie_el_cliente(self):
        self.client.login(username="cli", password="pass12345")
        self.client.post(reverse("orders:checkout"), self.datos(total="1", unit_price="1"), **HOST)
        self.assertEqual(Order.objects.get().total, Decimal("1800000"))


@override_settings(WOMPI_PUBLIC_KEY="pub_test_x", WOMPI_INTEGRITY_SECRET="integridad", WOMPI_EVENTS_SECRET="eventos")
class PagosTests(TestCase):
    def setUp(self):
        self.p = hacer_mueble(medidas=())
        self.o = Order.objects.create(
            customer_name="Ana", customer_phone="3001234567", address="Calle 1", payment_method="WOMPI", total=Decimal("1800000")
        )

    def test_url_wompi_lleva_firma_de_integridad_correcta(self):
        url = wompi.build_checkout_url(self.o)
        ref = wompi.build_reference(self.o)
        esperado = hashlib.sha256(f"{ref}180000000COPintegridad".encode()).hexdigest()
        self.assertIn(esperado, url)
        self.assertIn("amount-in-cents=180000000", url)

    def test_marcar_pagado_es_idempotente(self):
        self.assertTrue(common.mark_paid(self.o, "tx1"))
        self.assertFalse(common.mark_paid(self.o, "tx1"))
        self.o.refresh_from_db()
        self.assertEqual(self.o.status, Order.STATUS_PAID)
        self.assertFalse(common.mark_failed(self.o))

    def test_evento_wompi_con_firma_invalida_se_rechaza(self):
        r = self.client.post(reverse("payments:wompi_events"), data='{"event":"transaction.updated","data":{}}', content_type="application/json", **HOST)
        self.assertIn(r.status_code, (400, 401, 403))
        self.o.refresh_from_db()
        self.assertEqual(self.o.status, Order.STATUS_PENDING)


class PaginasLegalesTests(TestCase):
    def test_semilla_crea_paginas_legales_y_es_idempotente(self):
        call_command("seed_tienda", verbosity=0)
        call_command("seed_tienda", verbosity=0)
        for slug in ("politica-de-privacidad", "politica-de-cookies", "garantias", "terminos-y-condiciones", "compra-a-credito", "pqr"):
            self.assertEqual(PaginaInformativa.objects.filter(slug=slug).count(), 1)
            self.assertEqual(self.client.get(f"/p/{slug}/", **HOST).status_code, 200)
        self.assertEqual(ConfiguracionSitio.objects.count(), 1)

    def test_pie_enlaza_politicas(self):
        call_command("seed_tienda", verbosity=0)
        self.assertContains(self.client.get("/", **HOST), "Política de privacidad")

    def test_paginas_publicas_basicas(self):
        for url in ("/mapa-del-sitio/", "/ubicacion/", "/cuenta/entrar/", "/cuenta/registro/", "/catalogo/buscar/", "/carrito/"):
            self.assertEqual(self.client.get(url, **HOST).status_code, 200, url)


class ModeloPortadaTests(TestCase):
    """La seccion bajo el banner es el modelo (cama vestida), no una fila de productos."""

    def armar(self, con_b=True):
        cama = hacer_mueble("Cama Venecia", precio="2000000", medidas=())
        edredon = hacer_mueble("Edredon Bruma", precio="300000", medidas=())
        a = Ambiente.objects.create(title="Cama sola", image="familysday/a", is_active=True)
        AmbienteItem.objects.create(ambiente=a, product=cama, label="Cama", pos_x=50, pos_y=60)
        b = None
        if con_b:
            b = Ambiente.objects.create(title="Cama vestida", image="familysday/b", is_active=True)
            AmbienteItem.objects.create(ambiente=b, product=cama, label="Cama", pos_x=50, pos_y=60)
            AmbienteItem.objects.create(ambiente=b, product=edredon, label="Edredón", pos_x=40, pos_y=50)
        return Vitrina.objects.create(ambiente_a=a, ambiente_b=b)

    def test_modelo_con_cama_sola_y_vestida(self):
        self.armar()
        r = self.client.get("/", **HOST)
        self.assertContains(r, 'class="modelo"')
        self.assertContains(r, "data-doble")
        self.assertContains(r, "La cama sola")
        self.assertContains(r, "Con sus accesorios")
        self.assertContains(r, "$2.300.000")  # total de la cama vestida
        self.assertNotContains(r, "feature-tile")

    def test_modelo_solo_con_foto_a(self):
        self.armar(con_b=False)
        r = self.client.get("/", **HOST)
        self.assertContains(r, 'class="modelo"')
        self.assertNotContains(r, "data-doble")
        self.assertNotContains(r, "modelo__switch")

    def test_sin_modelo_no_hay_productos_bajo_el_banner(self):
        p = hacer_mueble(medidas=())
        p.destacado = True
        p.save()
        r = self.client.get("/", **HOST)
        self.assertNotContains(r, 'class="modelo"')
        self.assertNotContains(r, "feature-tile")
        self.assertContains(r, "Favoritos de la casa")


class PrecioAConsultarTests(TestCase):
    def test_precio_cero_se_muestra_como_a_consultar(self):
        p = hacer_mueble(precio="0", medidas=())
        r = self.client.get(p.get_absolute_url(), **HOST)
        self.assertContains(r, "Precio a consultar")
        self.assertContains(r, "Cotizar por WhatsApp")
        self.assertNotContains(r, "$0<")
        self.assertNotContains(r, "12 cuotas")

    def test_precio_cero_no_entra_al_carrito(self):
        p = hacer_mueble(precio="0", medidas=())
        self.client.post(reverse("orders:add_to_cart", args=[p.id]), {"color_id": p.default_color.id}, **HOST)
        self.assertNotContains(self.client.get(reverse("orders:cart_detail"), **HOST), "Resumen de compra")


class MarcaTests(TestCase):
    def test_icono_de_la_pestana_es_de_familys_day(self):
        from pathlib import Path as P
        from django.conf import settings
        svg = (P(settings.BASE_DIR) / "static" / "img" / "favicon.svg").read_text(encoding="utf-8")
        self.assertNotIn("777", svg)
        self.assertIn("Family", svg)
        self.assertContains(self.client.get("/", **HOST), "apple-touch-icon")
