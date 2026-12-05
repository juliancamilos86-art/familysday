/**
 * Ficha del mueble: al elegir una medida se actualiza el precio mostrado y el boton.
 * Los precios llegan en el JSON #precios-medida (calculados en el servidor con las
 * promociones vigentes); el cobro SIEMPRE se recalcula en el servidor.
 *
 * Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
 * Fecha: 2026-12-05
 */
(function () {
    "use strict";
    var datos = document.getElementById("precios-medida");
    var caja = document.querySelector("[data-precio-caja]");
    if (!datos || !caja) return;
    var precios;
    try { precios = JSON.parse(datos.textContent); } catch (e) { return; }
    var actual = caja.querySelector("[data-precio-actual]");
    var lista = caja.querySelector("[data-precio-lista]");
    var cuota = document.querySelector("[data-precio-cuota]");

    function pesos(v) { return "$" + String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }

    document.addEventListener("change", function (ev) {
        var t = ev.target;
        if (!t || t.name !== "medida_id") return;
        var p = precios[t.value];
        if (!p) return;
        if (actual) actual.textContent = pesos(p.precio);
        if (lista) { lista.textContent = pesos(p.lista); lista.hidden = p.lista <= p.precio; }
        if (cuota) cuota.textContent = pesos(p.precio / 12);
    });
})();
