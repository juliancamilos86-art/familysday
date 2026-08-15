/**
 * Comportamiento general del sitio (no especifico de ninguna pagina).
 */
(function () {
    // Las alertas (mensajes de Django) se ocultan solas despues de unos segundos.
    const alerts = document.querySelectorAll(".alert");
    alerts.forEach((alert) => {
        window.setTimeout(() => {
            alert.style.transition = "opacity 0.4s ease";
            alert.style.opacity = "0";
            window.setTimeout(() => alert.remove(), 400);
        }, 4000);
    });
})();
