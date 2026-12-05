/* Family's Day - Modelo de la portada (cama vestida).
   El mueble se muestra como en un maniqui: foto A (el mueble solo) y, si existe, foto B (el mismo
   mueble vestido con sus accesorios). Al pasar el mouse por la foto se revela la B en un circulo
   suave que sigue el cursor; con un clic, con Enter o con los botones se queda esa vista.
   Al pasar por una pieza de la lista se resalta su numero en la foto, y al reves.

   Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
   Fecha: 2026-12-05 */
(function () {
    "use strict";

    var root = document.querySelector("[data-vitrina]");
    if (!root) return;
    var modelo = root.querySelector("[data-vitrina-modelo]");
    var doble = root.hasAttribute("data-doble");
    var reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var r = 0, objetivo = 0, cuadro = null, fijando = false;

    function each(lista, fn) { Array.prototype.forEach.call(lista, fn); }
    function otro(e) { return e === "a" ? "b" : "a"; }
    function base() { return root.getAttribute("data-base"); }
    function estado() { return root.getAttribute("data-estado"); }

    /* ---- resaltar una pieza en la lista y en la foto ---- */
    function resaltar(n, si) {
        var e = estado();
        each(root.querySelectorAll('.vi--' + e + ' [data-vn="' + n + '"], .vpins--' + e + ' [data-vn="' + n + '"]'), function (el) {
            el.classList.toggle("is-hot", si);
        });
    }
    function limpiar() { each(root.querySelectorAll(".is-hot"), function (el) { el.classList.remove("is-hot"); }); }
    each(root.querySelectorAll("[data-vn]"), function (el) {
        var n = el.getAttribute("data-vn");
        el.addEventListener("pointerenter", function () { resaltar(n, true); });
        el.addEventListener("pointerleave", function () { resaltar(n, false); });
        el.addEventListener("focus", function () { resaltar(n, true); });
        el.addEventListener("blur", function () { resaltar(n, false); });
    });
    /* el clic en un numero de la foto abre la pieza sin cambiar la vista */
    each(root.querySelectorAll(".vpin"), function (pin) {
        pin.addEventListener("click", function (ev) { ev.stopPropagation(); });
    });

    /* ---- botones de la vista y accesibilidad ---- */
    function sincronizar() {
        var e = estado();
        each(root.querySelectorAll("[data-vitrina-ir]"), function (b) {
            b.setAttribute("aria-pressed", b.getAttribute("data-vitrina-ir") === e ? "true" : "false");
        });
        each(root.querySelectorAll(".vi, .vt"), function (el) {
            var visible = el.classList.contains("vi--" + e) || el.classList.contains("vt--" + e);
            if (visible) el.removeAttribute("aria-hidden"); else el.setAttribute("aria-hidden", "true");
        });
        each(root.querySelectorAll(".mtag"), function (t) {
            t.tabIndex = t.classList.contains("mtag--" + e) ? 0 : -1;
        });
        limpiar();
    }
    function ponerEstado(e) { root.setAttribute("data-estado", e); sincronizar(); }

    if (!doble || !modelo) { sincronizar(); return; }

    /* ---- revelado de la foto B en un circulo suave ---- */
    function pintar() { modelo.style.setProperty("--r", r.toFixed(1) + "px"); }

    function terminarFijar() {
        fijando = false;
        root.setAttribute("data-base", otro(base()));
        ponerEstado(base());
        root.classList.remove("is-hover");
        r = 0; objetivo = 0; pintar();
    }

    function animar() {
        var d = objetivo - r;
        if (Math.abs(d) < 0.6) {
            r = objetivo; cuadro = null; pintar();
            if (fijando) terminarFijar();
            return;
        }
        r += d * (fijando ? 0.12 : 0.18);
        pintar();
        cuadro = window.requestAnimationFrame(animar);
    }

    function ir(valor) {
        objetivo = valor;
        if (reducir) { r = valor; pintar(); if (fijando) terminarFijar(); return; }
        if (!cuadro) cuadro = window.requestAnimationFrame(animar);
    }

    function posicion(ev) {
        var b = modelo.getBoundingClientRect();
        modelo.style.setProperty("--mx", (ev.clientX - b.left).toFixed(0) + "px");
        modelo.style.setProperty("--my", (ev.clientY - b.top).toFixed(0) + "px");
    }

    function vistaPrevia(si) {
        root.classList.toggle("is-hover", si);
        ponerEstado(si ? otro(base()) : base());
    }

    function fijar(ev) {
        if (fijando) return;
        fijando = true;
        if (ev && typeof ev.clientX === "number" && (ev.clientX || ev.clientY)) posicion(ev);
        else { modelo.style.setProperty("--mx", "50%"); modelo.style.setProperty("--my", "50%"); }
        ponerEstado(otro(base()));
        var b = modelo.getBoundingClientRect();
        ir(Math.hypot(b.width, b.height) * 1.15);
    }

    modelo.addEventListener("pointerenter", function (ev) {
        if (ev.pointerType !== "mouse" || fijando) return;
        posicion(ev);
        vistaPrevia(true);
        ir(Math.max(130, modelo.clientWidth * 0.32));
    });
    modelo.addEventListener("pointermove", function (ev) { if (ev.pointerType === "mouse" && !fijando) posicion(ev); });
    modelo.addEventListener("pointerleave", function (ev) {
        if (ev.pointerType !== "mouse" || fijando) return;
        vistaPrevia(false);
        ir(0);
    });
    modelo.addEventListener("click", fijar);
    modelo.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); fijar(); }
    });
    each(root.querySelectorAll("[data-vitrina-ir]"), function (b) {
        b.addEventListener("click", function () {
            if (b.getAttribute("data-vitrina-ir") !== base()) fijar();
        });
    });
    sincronizar();

    window.fdVitrina = { otro: otro };
})();
