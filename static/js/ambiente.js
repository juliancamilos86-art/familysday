/* Family's Day - Ambiente completo: quitar muebles, cambiar color y total en vivo. */
(function () {
    "use strict";

    var form = document.querySelector("[data-ambiente]");
    if (!form) return;
    var items = Array.prototype.slice.call(form.querySelectorAll("[data-ambiente-item]"));
    var totalEl = form.querySelector("[data-ambiente-total]");
    var cuenta = form.querySelector("[data-ambiente-count]");
    var boton = form.querySelector("[data-ambiente-btn]");
    var escena = document.querySelector(".ambiente__foto");

    function pesos(v) { return "$" + String(v).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }

    function actualizar() {
        var suma = 0, n = 0;
        items.forEach(function (li) {
            var check = li.querySelector(".aitem__check");
            var dentro = check.checked;
            li.classList.toggle("is-fuera", !dentro);
            var medida = li.querySelector(".aitem__medida");
            if (medida) { medida.required = dentro; medida.disabled = !dentro; }
            Array.prototype.forEach.call(li.querySelectorAll('input[type="radio"]'), function (r) { r.disabled = !dentro; });
            var num = li.getAttribute("data-look-n");
            if (escena && num) {
                Array.prototype.forEach.call(escena.querySelectorAll('[data-look-dot="' + num + '"]'), function (d) { d.classList.toggle("is-fuera", !dentro); });
            }
            var valor = parseInt(li.getAttribute("data-valor"), 10) || 0;
            if (medida && medida.selectedOptions && medida.selectedOptions[0] && medida.selectedOptions[0].getAttribute("data-precio")) {
                valor = parseInt(medida.selectedOptions[0].getAttribute("data-precio"), 10) || valor;
            }
            if (dentro) { suma += valor; n += 1; }
        });
        totalEl.textContent = pesos(suma);
        if (cuenta) cuenta.textContent = n;
        boton.disabled = n === 0;
        if (n === 0) boton.textContent = "Marca al menos un mueble";
        else if (n === items.length) boton.textContent = "Agregar ambiente al carrito";
        else boton.textContent = "Agregar " + n + (n === 1 ? " mueble" : " muebles") + " al carrito";
    }

    form.addEventListener("change", function (ev) {
        var t = ev.target;
        if (t.type === "radio" && t.getAttribute("data-img")) {
            var img = t.closest("[data-ambiente-item]").querySelector("[data-oitem-img], [data-aitem-img]");
            if (img) img.src = t.getAttribute("data-img");
        }
        actualizar();
    });

    actualizar();
})();
