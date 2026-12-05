# Almacén de Muebles Family's Day

Autor: Julián Camilo Quintero Martínez - Junior Infrastructure Engineer
Fecha: 2026-12-05

Tienda en línea de muebles fabricados en Madrid, Cundinamarca. Django 5.2, Neon (PostgreSQL), Cloudinary y Render.

## Qué incluye

- Portada con franja de anuncio, banners, beneficios, medios de pago, sección de promociones, categorías con "Ver colección", ofertas, ambientes completos, "Inspírate", compra a cuotas, alto volumen y llamado final.
- Interruptor animado de modo claro y oscuro (pixel-art con la casa de Family's Day). El modo claro es el predeterminado.
- Catálogo con colores (la foto cambia), medidas con valor adicional, ficha técnica y cuota estimada.
- Promociones con porcentaje, fechas, cuenta regresiva y aplicación automática en carrito y pago.
- Ambientes: foto de un espacio con muebles numerados; se compra completo o por piezas.
- Pagos: Wompi (tarjeta y PSE), Addi y Sistecrédito, con confirmación firmada y verificación del monto en el servidor. Si una pasarela no está configurada, el pedido pasa a un asesor por WhatsApp.
- Páginas legales (privacidad, cookies, garantías, términos, compra a crédito, PQR) y aviso de cookies.
- Todo se administra desde `/admin/`.

## Desarrollo local

```bash
python -m venv venv && source venv/bin/activate   # en Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_tienda
python manage.py createsuperuser
python manage.py runserver
python manage.py test
```

## Despliegue en Render

`render.yaml` y `build.sh` ya están listos: el build instala dependencias, recoge estáticos, migra y ejecuta `seed_tienda` (no pisa lo que edites). Carga en Render las variables de `.env.example`; las de pasarelas se obtienen en los paneles de Wompi, Addi y Sistecrédito. Las llaves nunca se guardan en el repositorio.

Webhooks a configurar en cada pasarela (reemplaza el dominio si cambia):

- Wompi, URL de eventos: `https://familysday-madrid.onrender.com/pagos/wompi/eventos/`
- Addi, callback: `https://familysday-madrid.onrender.com/pagos/addi/aviso/`
- Sistecrédito, notificación: `https://familysday-madrid.onrender.com/pagos/sistecredito/aviso/`

## Cómo editar el contenido

Panel `/admin/`: Configuración del sitio (textos de la portada, logo, anuncio), Banners, Promociones, Categorías, Productos (colores, medidas, ficha técnica, destacado), Ambientes y Vitrina, Banners promocionales, Tarjetas de ideas, Medios de pago y Páginas informativas.
