# Family's Day Madrid - E-commerce

Tienda online para el Almacén de Muebles Family's Day (Madrid, Cundinamarca).
Django + Cloudinary (imágenes) + Wompi/Sistecrédito (pagos) + Render (hosting).

## Arquitectura del proyecto

Sigue el patrón MVT de Django (el "MVC" de Django: Model-View-Template, donde
Django mismo actúa como Controller), con el HTML y el JS completamente
separados:

```
familysday/
├── familysday/          # Configuración global del proyecto (settings, urls raíz)
├── core/                 # App: home / landing principal
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── context_processors.py
│   └── templates/core/
├── catalog/               # App: categorías, productos, colores (el catálogo)
│   ├── models.py           # Category, Product, ProductColor, Banner
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── templates/catalog/
├── orders/                 # App: carrito de compras y pedidos
│   ├── models.py             # Order, OrderItem
│   ├── cart.py                 # Lógica del carrito (separada de views.py)
│   ├── views.py
│   ├── urls.py
│   └── templates/orders/
├── payments/                # Integraciones de pago (independientes de las apps)
│   ├── wompi.py
│   └── sistecredito.py
├── templates/                 # Plantillas globales compartidas (base.html, navbar, footer)
│   └── includes/
├── static/                     # TODO el CSS y JS del sitio, en archivos aparte
│   ├── css/main.css
│   └── js/
│       ├── main.js
│       └── color-switch.js
├── build.sh, Procfile, render.yaml   # Despliegue en Render
└── requirements.txt
```

Ningún archivo `.html` tiene JavaScript inline: toda la lógica de interfaz
(el cambio de imagen al elegir color, el auto-cierre de alertas) vive en
`static/js/*.js`, y los templates solo tienen `data-*` atributos que esos
scripts leen.

## 1. Instalación local

```bash
git clone <tu-repo>
cd familysday

python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edita .env y pon al menos tus credenciales de Cloudinary para ver imágenes

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abre http://127.0.0.1:8000 para el sitio y http://127.0.0.1:8000/admin para
el panel de administración, donde se cargan categorías, productos, colores
(con su imagen) y banners de oferta.

## 2. Cargar el primer contenido

Todo el contenido (categorías, productos, colores/imágenes, banners) se
administra desde `/admin/` — no hay datos hardcodeados en el código.
Pasos sugeridos:

1. Crear las categorías: Salas, Comedores, Camas, Colchones, Armarios.
2. Crear un Banner activo para la oferta principal del home.
3. Crear un Producto, y dentro de él (inline) agregar sus colores, cada
   uno con su propia imagen — así funciona el selector de color.

## 3. Subir a Git

```bash
git init
git add .
git commit -m "Proyecto inicial Family's Day Madrid"
git branch -M main
git remote add origin <url-de-tu-repositorio>
git push -u origin main
```

El `.gitignore` ya excluye `.env`, `db.sqlite3`, `staticfiles/` y `media/`,
así que ninguna credencial ni archivo generado se sube al repo.

## 4. Desplegar en Render

**Opción A - con Blueprint (usa render.yaml automáticamente):**

1. En Render: New > Blueprint > conecta tu repositorio de GitHub.
2. Render lee `render.yaml` y crea el servicio web + la base de datos
   Postgres automáticamente.
3. Ve a la pestaña Environment del servicio y completa los valores marcados
   como `sync: false` (Cloudinary, Wompi, Sistecrédito, WhatsApp) — estos
   NO se guardan en el repo, se cargan manualmente ahí por seguridad.

**Opción B - manual:**

1. New > Web Service > conecta el repositorio.
2. Build Command: `./build.sh`
3. Start Command: `gunicorn familysday.wsgi:application`
4. Agrega una base de datos PostgreSQL desde Render y copia su
   `DATABASE_URL` interno a las variables de entorno del servicio web.
5. Agrega el resto de variables de entorno (ver `.env.example`).

## 5. Cloudinary

1. Crea una cuenta gratuita en cloudinary.com.
2. En el Dashboard copia: Cloud name, API Key, API Secret.
3. Pégalos en las variables de entorno (`CLOUDINARY_CLOUD_NAME`,
   `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`), tanto en tu `.env` local
   como en Render.
4. Con eso, cada vez que subas una imagen de producto desde `/admin/`, se
   guarda automáticamente en Cloudinary (no en el servidor de Render, cuyo
   disco es efímero).

## 6. Wompi

`payments/wompi.py` arma la URL del checkout hospedado de Wompi. Antes de
producción falta:

- Configurar `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY` y `WOMPI_EVENTS_SECRET`
  reales (se obtienen en dashboard.wompi.co).
- Implementar `verify_webhook_signature()` con el algoritmo exacto que
  documenta Wompi para eventos, y crear el endpoint que reciba ese webhook
  y marque el pedido como pagado (`Order.status = PAID`) — nunca confiar
  solo en la redirección del navegador para eso.

## 7. Sistecrédito

Por ahora, un pedido con este método de pago queda registrado y el equipo
comercial (Daniel Méndez / Eliana Ayala) da seguimiento manual por teléfono.
`payments/sistecredito.py` deja el punto de extensión listo para cuando
exista el convenio y las credenciales de API reales.

## Comandos útiles

```bash
python manage.py makemigrations    # despues de cambiar algun models.py
python manage.py migrate
python manage.py collectstatic      # antes de desplegar, junta el CSS/JS
python manage.py createsuperuser
```
