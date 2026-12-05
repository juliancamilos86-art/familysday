/* Family's Day - efectos de la portada: tarjetas carpeta con un mueble que sube y aparicion suave.
   No cambia textos ni enlaces. Si falla, las tarjetas y franjas se ven con el CSS solo.

   Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
   Fecha: 2026-12-05 */
(function () {
    "use strict";
    var html = document.documentElement;
    var reducir = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    var LINEA = 'fill="url(#fd-dorado)" stroke="rgba(255,255,255,.85)" stroke-width="2.2" stroke-linejoin="round"';
    var BRILLO = 'fill="url(#fd-brillo)" stroke="none"';
    var TRAZO = 'fill="none" stroke="rgba(16,38,76,.45)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
    var FORMAS = {
        sofa: { v: "0 0 140 90", d: "M14 36 C14 24 24 18 34 18 L106 18 C116 18 126 24 126 36 L126 44 C132 46 134 52 132 58 L132 74 L8 74 L8 58 C6 52 8 46 14 44 Z", extra: '<path d="M34 44 L106 44 L106 60 L34 60 Z" ' + TRAZO + '/><path d="M14 74 L14 84 M126 74 L126 84" ' + TRAZO + '/>' },
        cama: { v: "0 0 150 90", d: "M6 30 L6 78 L144 78 L144 52 C144 44 138 38 130 38 L40 38 L40 30 C40 24 36 20 30 20 L16 20 C10 20 6 24 6 30 Z", extra: '<path d="M46 38 L46 22 C46 18 52 16 56 16 L90 16 C96 16 100 20 100 26 L100 38" ' + TRAZO + '/><path d="M6 66 L144 66" ' + TRAZO + '/>' },
        mesa: { v: "0 0 140 90", d: "M10 22 L130 22 L130 32 L10 32 Z M24 32 L24 82 L34 82 L34 32 Z M106 32 L106 82 L116 82 L116 32 Z", extra: '<path d="M10 22 C40 14 100 14 130 22" ' + TRAZO + '/>' },
        lampara: { v: "0 0 100 120", d: "M30 12 L70 12 L84 54 L16 54 Z M46 54 L54 54 L54 100 L46 100 Z M28 100 L72 100 L72 108 L28 108 Z", extra: '<path d="M30 12 L70 12" ' + TRAZO + '/>' },
        chispa: { v: "0 0 120 120", d: "M60 6 L73 47 L114 60 L73 73 L60 114 L47 73 L6 60 L47 47 Z", extra: "" }
    };
    function quitarTildes(t) {
        t = String(t || "").toLowerCase();
        return typeof t.normalize === "function" ? t.normalize("NFD").replace(/[̀-ͯ]/g, "") : t;
    }
    function tipo(card) {
        var partes = ["small", ".link-accent", "h3"].map(function (s) { var e = card.querySelector(s); return e ? e.textContent : ""; });
        var t = quitarTildes(partes.join(" "));
        if (/sala|sofa|sillon|poltrona|mueble/.test(t)) return "sofa";
        if (/cama|alcoba|colchon|dormitorio|descanso|habitacion/.test(t)) return "cama";
        if (/comedor|mesa|silla|cocina|escritorio/.test(t)) return "mesa";
        if (/lamp|luz|decora|armario|closet/.test(t)) return "lampara";
        return "chispa";
    }
    function definiciones() {
        if (document.querySelector(".fd-defs")) return;
        var s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        s.setAttribute("class", "fd-defs"); s.setAttribute("width", "0"); s.setAttribute("height", "0"); s.setAttribute("aria-hidden", "true"); s.setAttribute("focusable", "false");
        s.innerHTML = '<defs><linearGradient id="fd-dorado" x1="0" y1="0" x2="1" y2="1">' +
            '<stop offset="0" stop-color="#fff2c2"/><stop offset=".35" stop-color="#ffd45c"/><stop offset=".7" stop-color="#f2b705"/><stop offset="1" stop-color="#c99404"/></linearGradient>' +
            '<linearGradient id="fd-brillo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".8"/><stop offset=".45" stop-color="#fff" stop-opacity=".12"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>';
        document.body.appendChild(s);
    }
    function carpetas() {
        var cards = document.querySelectorAll(".guia");
        if (!cards.length) return;
        definiciones();
        Array.prototype.forEach.call(cards, function (card) {
            if (card.querySelector(".guia__objeto")) return;
            if (!card.classList.contains("has-img")) {
                var f = FORMAS[tipo(card)];
                var o = document.createElement("span");
                o.className = "guia__objeto"; o.setAttribute("aria-hidden", "true");
                o.innerHTML = '<svg viewBox="' + f.v + '" focusable="false"><path d="' + f.d + '" ' + LINEA + '/><path d="' + f.d + '" ' + BRILLO + '/>' + f.extra + '</svg>';
                card.insertBefore(o, card.firstChild);
            }
            if (reducir) return;
            var cuadro = null, px = 0, py = 0;
            card.addEventListener("pointermove", function (e) {
                if (e.pointerType === "touch") return;
                var r = card.getBoundingClientRect();
                px = ((e.clientX - r.left) / r.width - 0.5) * 2; py = ((e.clientY - r.top) / r.height - 0.5) * 2;
                if (!cuadro) cuadro = window.requestAnimationFrame(function () { cuadro = null; card.style.setProperty("--px", px.toFixed(3)); card.style.setProperty("--py", py.toFixed(3)); });
            });
            card.addEventListener("pointerleave", function () { card.style.setProperty("--px", "0"); card.style.setProperty("--py", "0"); });
        });
    }

    function franjas() {
        var cta = document.querySelector(".cta-final");
        if (cta && !cta.querySelector(".cta-final__marca")) {
            var m = document.createElement("div");
            m.className = "cta-final__marca"; m.setAttribute("aria-hidden", "true");
            m.innerHTML = "<span>Hogar</span><span>Familia</span><span>Confort</span><span>Family&rsquo;s Day</span>";
            cta.insertBefore(m, cta.firstChild);
        }
        if (reducir || typeof IntersectionObserver !== "function") return;
        var cosas = [];
        Array.prototype.forEach.call(document.querySelectorAll(".guia"), function (e, i) { e.style.setProperty("--d", (i * 0.09).toFixed(2) + "s"); cosas.push(e); });
        Array.prototype.forEach.call(document.querySelectorAll(".bulk .container, .cta-final .container, .pf, .credito__paso, .cat-card"), function (e, i) { e.style.setProperty("--d", ((i % 4) * 0.08).toFixed(2) + "s"); cosas.push(e); });
        if (!cosas.length) return;
        var io = new IntersectionObserver(function (en) {
            en.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add("is-vista"); io.unobserve(x.target); } });
        }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
        cosas.forEach(function (e) { e.classList.add("v27-rev"); io.observe(e); });
        html.classList.add("fd-v27");
        window.setTimeout(function () { cosas.forEach(function (e) { e.classList.add("is-vista"); }); }, 6000);
    }

    function iniciar() { try { carpetas(); } catch (e) { /* las tarjetas se ven con el CSS solo */ } try { franjas(); } catch (e2) { /* las franjas se ven normales */ } }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
