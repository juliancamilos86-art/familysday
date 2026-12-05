/* Family's Day - efecto del banner: revelacion natural.
   Al mover el mouse sobre un banner aparece la otra foto (la "Imagen que se revela" del admin)
   como si se limpiara un vidrio empanado: un pincel suave de bordes difuminados que sigue al
   cursor y se desvanece despacio. Sin lineas, sin brillos ni chispas: solo la foto.
   Rendimiento: la mascara se pinta a baja resolucion (al ampliarse queda difuminada), no dibuja
   nada si no hay movimiento, la pestana esta oculta o el banner no se ve.
   Respeta "reducir animaciones" y "ahorro de datos". Si este archivo falla, revelar.js dibuja
   la version anterior.

   Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
   Fecha: 2026-12-05 */
(function () {
    "use strict";

    var fuente = document.getElementById("banners-revelar");
    if (!fuente) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (navigator.connection && navigator.connection.saveData) return;
    if (typeof Path2D !== "function") return;
    var conMouse = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    var datos;
    try { datos = JSON.parse(fuente.textContent); } catch (e) { return; }
    window.fdEstela = true;
    var VIDA = 1700, PASO = 6, MAX_PUNTOS = 420, ESCALA_M = 0.25;
    var ultimoMouse = -1e9;

    /* pincel suave: un circulo con borde muy difuminado, se dibuja una sola vez */
    var PINCEL = null;
    function pincel() {
        if (PINCEL) return PINCEL;
        var N = 128, cv = document.createElement("canvas"); cv.width = cv.height = N;
        var x = cv.getContext("2d"), g = x.createRadialGradient(N / 2, N / 2, 0, N / 2, N / 2, N / 2);
        g.addColorStop(0, "rgba(0,0,0,1)");
        g.addColorStop(0.35, "rgba(0,0,0,.9)");
        g.addColorStop(0.65, "rgba(0,0,0,.45)");
        g.addColorStop(1, "rgba(0,0,0,0)");
        x.fillStyle = g; x.fillRect(0, 0, N, N);
        PINCEL = cv;
        return cv;
    }

    /* textura suave para que el borde no sea un circulo perfecto, se hace una sola vez */
    var RUIDO = null;
    function ruido() {
        if (RUIDO) return RUIDO;
        var N = 128, cv = document.createElement("canvas"); cv.width = cv.height = N;
        var x = cv.getContext("2d"), img = x.createImageData(N, N), d = img.data;
        function h(i, j, s) { var v = Math.sin((i % s) * 127.1 + (j % s) * 311.7 + s * 17.3) * 43758.5453; return v - Math.floor(v); }
        function vn(px, py, s) {
            var i = Math.floor(px), j = Math.floor(py), fx = px - i, fy = py - j;
            fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
            var a = h(i, j, s), b = h(i + 1, j, s), c = h(i, j + 1, s), e = h(i + 1, j + 1, s);
            return a + (b - a) * fx + (c - a) * fy + (a - b - c + e) * fx * fy;
        }
        for (var y = 0; y < N; y++) for (var xx = 0; xx < N; xx++) {
            var v = 0, amp = 0.55, f = 4;
            for (var o = 0; o < 4; o++) { v += amp * vn(xx / N * f, y / N * f, f); amp *= 0.5; f *= 2; }
            v = Math.max(0, Math.min(1, (v - 0.38) * 2.1));
            var k = (y * N + xx) * 4; d[k] = d[k + 1] = d[k + 2] = 0; d[k + 3] = Math.round(v * v * 255);
        }
        x.putImageData(img, 0, 0);
        RUIDO = cv;
        return cv;
    }

    function pintor(el) {
        if (el.tagName === "IMG") return { host: el.parentNode, estilo: getComputedStyle(el), img: el };
        var capas = [null, "::before", "::after"];
        for (var i = 0; i < capas.length; i++) {
            var cs = getComputedStyle(el, capas[i]);
            if (cs.backgroundImage && cs.backgroundImage.indexOf("url(") > -1) return { host: el, estilo: cs };
        }
        return { host: el, estilo: getComputedStyle(el) };
    }
    function medida(v, total, natural) {
        if (!v || v === "auto") return null;
        if (v.indexOf("%") > -1) return total * parseFloat(v) / 100;
        var n = parseFloat(v);
        return isNaN(n) ? natural : n;
    }
    function desplazamiento(v, libre) {
        if (!v) return libre / 2;
        if (v === "left" || v === "top") return 0;
        if (v === "right" || v === "bottom") return libre;
        if (v === "center") return libre / 2;
        if (v.indexOf("%") > -1) return libre * parseFloat(v) / 100;
        return parseFloat(v) || 0;
    }
    function encaje(W, H, iw, ih, tam, pos) {
        var w, h;
        tam = (tam || "cover").split(",")[0].trim();
        if (tam === "cover" || tam === "contain" || tam === "fill") {
            if (tam === "fill") { w = W; h = H; } else {
                var s = tam === "cover" ? Math.max(W / iw, H / ih) : Math.min(W / iw, H / ih);
                w = iw * s; h = ih * s;
            }
        } else {
            var p = tam.split(" ");
            w = medida(p[0], W, iw); h = medida(p[1], H, ih);
            if (w === null && h === null) { w = iw; h = ih; } else if (w === null) { w = iw * h / ih; } else if (h === null) { h = ih * w / iw; }
        }
        var pp = (pos || "50% 50%").split(",")[0].trim().split(" ");
        return { x: desplazamiento(pp[0], W - w), y: desplazamiento(pp[1] || "50%", H - h), w: w, h: h };
    }

    /* Pide a Cloudinary la foto oculta en el ancho justo para esta pantalla */
    function urlJusta(url, ancho) {
        var w = Math.min(2000, Math.max(640, Math.ceil(ancho * Math.min(window.devicePixelRatio || 1, 1.5) / 160) * 160));
        return url.replace(/([,/])w_\d+/, "$1w_" + w);
    }

    function montar(el, url) {
        var info = pintor(el);
        var cargada = false;
        function cargar() {
            if (cargada) return;
            cargada = true;
            var foto = new Image();
            foto.decoding = "async";
            foto.onload = function () {
                var listo = foto.decode ? foto.decode() : Promise.resolve();
                listo.catch(function () {}).then(function () { preparar(el, info.host, info, foto); });
            };
            foto.src = urlJusta(url, el.offsetWidth || window.innerWidth);
        }
        if ("IntersectionObserver" in window) {
            var io = new IntersectionObserver(function (ent) {
                if (ent.some(function (x) { return x.isIntersecting; })) { io.disconnect(); cargar(); }
            }, { rootMargin: "300px" });
            io.observe(el);
        } else {
            cargar();
        }
        if (conMouse) el.addEventListener("pointerenter", cargar, { once: true });
    }

    function preparar(el, host, info, foto) {
        if (getComputedStyle(host).position === "static") host.style.position = "relative";
        var lienzo = document.createElement("canvas");
        lienzo.className = "fd-estela";
        lienzo.setAttribute("aria-hidden", "true");
        var st = lienzo.style;
        st.position = "absolute";
        st.pointerEvents = "none";
        st.contain = "strict";
        var cs = info.estilo;
        var z = parseInt(cs.zIndex, 10);
        st.zIndex = isNaN(z) ? "0" : String(z);
        ["maskImage", "webkitMaskImage", "maskComposite", "webkitMaskComposite", "maskSize", "webkitMaskSize", "maskPosition", "webkitMaskPosition", "maskRepeat", "webkitMaskRepeat"].forEach(function (k) {
            if (cs[k] && cs[k] !== "none" && cs[k] !== "auto") st[k] = cs[k];
        });
        if (info.img) host.insertBefore(lienzo, info.img.nextSibling);
        else { st.left = "0"; st.top = "0"; st.width = "100%"; st.height = "100%"; host.appendChild(lienzo); }

        var ctx = lienzo.getContext("2d");
        var capa = document.createElement("canvas"), cctx = capa.getContext("2d");
        var masc = document.createElement("canvas"), mctx = masc.getContext("2d");
        var patron = null;
        try { patron = mctx.createPattern(ruido(), "repeat"); } catch (e) { patron = null; }
        var brocha = pincel();
        var puntos = [], cuadro = null, W = 0, H = 0, R = 80, caja = null;
        var suave = null, demoActiva = false, visible = true, rect = null, pendientes = [];

        function medir() {
            if (info.img) {
                st.left = info.img.offsetLeft + "px"; st.top = info.img.offsetTop + "px";
                st.width = info.img.offsetWidth + "px"; st.height = info.img.offsetHeight + "px";
            }
            W = lienzo.offsetWidth; H = lienzo.offsetHeight;
            if (!W || !H) return false;
            var dpr = Math.min(window.devicePixelRatio || 1, 1.25);
            lienzo.width = capa.width = Math.round(W * dpr);
            lienzo.height = capa.height = Math.round(H * dpr);
            masc.width = Math.max(1, Math.round(W * ESCALA_M)); masc.height = Math.max(1, Math.round(H * ESCALA_M));
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            mctx.setTransform(ESCALA_M, 0, 0, ESCALA_M, 0, 0);
            ctx.imageSmoothingQuality = cctx.imageSmoothingQuality = mctx.imageSmoothingQuality = "high";
            R = Math.max(55, Math.min(150, Math.min(W, H) * 0.16));
            var estilo = info.img ? getComputedStyle(info.img) : info.estilo;
            caja = info.img
                ? encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.objectFit || "fill", estilo.objectPosition)
                : encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.backgroundSize, estilo.backgroundPosition);
            rect = null;
            return true;
        }

        function pedirCuadro() { if (!cuadro && visible) cuadro = window.requestAnimationFrame(dibujar); }

        function agregar(x, y, ahora) {
            if (!suave) suave = { x: x, y: y };
            /* el pincel sigue al cursor con un poco de inercia: trazo mas organico */
            suave.x += (x - suave.x) * 0.28;
            suave.y += (y - suave.y) * 0.28;
            var ult = puntos[puntos.length - 1];
            if (ult) {
                var dx = suave.x - ult.x, dy = suave.y - ult.y, dist = Math.hypot(dx, dy);
                if (dist < PASO) return;
                for (var k = PASO; k < dist; k += PASO) puntos.push({ x: ult.x + dx * k / dist, y: ult.y + dy * k / dist, t: ahora });
            }
            puntos.push({ x: suave.x, y: suave.y, t: ahora });
            if (puntos.length > MAX_PUNTOS) puntos.splice(0, puntos.length - MAX_PUNTOS);
        }

        function suavizado(v) { return v * v * (3 - 2 * v); }

        function dibujar() {
            cuadro = null;
            var ahora = performance.now();
            if (pendientes.length) {
                for (var e = 0; e < pendientes.length; e++) agregar(pendientes[e][0], pendientes[e][1], ahora);
                pendientes.length = 0;
            }
            var inicio = 0;
            while (inicio < puntos.length && ahora - puntos[inicio].t >= VIDA) inicio++;
            if (inicio) puntos.splice(0, inicio);
            ctx.clearRect(0, 0, W, H);
            if (!puntos.length || !caja) { suave = null; return; }

            /* 1) mascara: toques de pincel suave que se apagan con la edad */
            mctx.globalCompositeOperation = "source-over";
            mctx.clearRect(0, 0, W, H);
            for (var i = 0; i < puntos.length; i++) {
                var v = 1 - (ahora - puntos[i].t) / VIDA;
                if (v <= 0) continue;
                var rad = R * (0.7 + 0.3 * v);
                mctx.globalAlpha = 0.22 * suavizado(v);
                mctx.drawImage(brocha, puntos[i].x - rad, puntos[i].y - rad, rad * 2, rad * 2);
            }
            mctx.globalAlpha = 1;
            /* borde organico muy leve, como acuarela (sin lineas) */
            if (patron) {
                mctx.globalCompositeOperation = "destination-out";
                var ox = (ahora * 0.01) % 128, oy = (ahora * 0.006) % 128;
                mctx.save(); mctx.translate(-ox * 2, -oy * 2); mctx.scale(2.6, 2.6);
                mctx.globalAlpha = 0.28; mctx.fillStyle = patron; mctx.fillRect(-128, -128, W / 2.6 + 512, H / 2.6 + 512);
                mctx.restore();
                mctx.globalAlpha = 1; mctx.globalCompositeOperation = "source-over";
            }

            /* 2) la otra foto solo donde paso el pincel */
            cctx.globalCompositeOperation = "source-over";
            cctx.clearRect(0, 0, W, H);
            cctx.drawImage(masc, 0, 0, W, H);
            cctx.globalCompositeOperation = "source-in";
            cctx.drawImage(foto, caja.x, caja.y, caja.w, caja.h);
            cctx.globalCompositeOperation = "source-over";
            ctx.drawImage(capa, 0, 0, W, H);
            pedirCuadro();
        }

        function demo() {
            if (demoActiva || !visible || !lienzo.offsetWidth || document.hidden) return;
            if (!W && !medir()) return;
            if (performance.now() - ultimoMouse < 2500) return;
            demoActiva = true;
            suave = null;
            /* una pasada lenta y horizontal por la parte derecha, para mostrar que hay otra foto */
            var inicio = performance.now(), dur = 2200;
            var y0 = H * 0.55, x0 = W * (W > 700 ? 0.5 : 0.25), x1 = W * 0.9;
            (function paso() {
                var ahora = performance.now();
                var k = Math.min(1, (ahora - inicio) / dur);
                var e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
                pendientes.push([x0 + (x1 - x0) * e, y0 + Math.sin(e * Math.PI) * H * -0.12]);
                pedirCuadro();
                if (k < 1 && visible) window.requestAnimationFrame(paso); else demoActiva = false;
            })();
        }

        if (conMouse) {
            el.addEventListener("pointermove", function (ev) {
                if (ev.pointerType !== "mouse") return;
                ultimoMouse = performance.now();
                if (!W && !medir()) return;
                if (!rect) rect = lienzo.getBoundingClientRect();
                var lista = ev.getCoalescedEvents ? ev.getCoalescedEvents() : null;
                if (!lista || !lista.length) lista = [ev];
                for (var i = 0; i < lista.length; i++) pendientes.push([lista[i].clientX - rect.left, lista[i].clientY - rect.top]);
                pedirCuadro();
            }, { passive: true });
            el.addEventListener("pointerleave", function () { suave = null; });
        }
        window.addEventListener("scroll", function () { rect = null; }, { passive: true });
        var esperaResize = null;
        window.addEventListener("resize", function () {
            window.clearTimeout(esperaResize);
            esperaResize = window.setTimeout(function () { W = 0; medir(); }, 150);
        });
        document.addEventListener("visibilitychange", function () {
            if (document.hidden) { puntos.length = 0; pendientes.length = 0; }
        });
        medir();

        /* Pasada al aparecer el banner y cada vez que el carrusel lo muestra; nada si no se ve */
        var item = el.closest(".carousel-item");
        var carrusel = el.closest(".carousel");
        function siVisible() {
            if (item && !item.classList.contains("active")) return;
            window.setTimeout(demo, 600);
        }
        if (carrusel) carrusel.addEventListener("slid.bs.carousel", siVisible);
        if ("IntersectionObserver" in window) {
            var primera = true;
            new IntersectionObserver(function (ent) {
                ent.forEach(function (x) {
                    visible = x.isIntersecting;
                    if (!visible) { puntos.length = 0; pendientes.length = 0; ctx.clearRect(0, 0, W, H); }
                    else if (primera) { primera = false; siVisible(); }
                });
            }, { threshold: 0.35 }).observe(el);
        } else {
            siVisible();
        }
    }

    function escapar(t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    function iniciar() {
        var candidatos = Array.prototype.slice.call(document.querySelectorAll("[style], img"));
        datos.forEach(function (d) {
            if (!d.id) return;
            var patron = new RegExp(escapar(d.id) + "(?=[.'\")?#\\s&]|$)");
            candidatos.forEach(function (el) {
                if (el.__fdEstela) return;
                var texto = el.tagName === "IMG" ? (el.currentSrc || el.src || "") : (el.getAttribute("style") || "");
                if (patron.test(texto)) { el.__fdEstela = true; montar(el, d.alt); }
            });
        });
    }
    if ("requestIdleCallback" in window) window.requestIdleCallback(iniciar, { timeout: 1200 }); else window.setTimeout(iniciar, 200);
})();
