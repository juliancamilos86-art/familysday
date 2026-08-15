/**
 * Selector de color en la ficha de producto.
 * Al hacer click en un swatch, cambia la imagen principal (con un fade suave)
 * y actualiza el input oculto que se envia al agregar al carrito.
 * No depende de ningun framework, solo del DOM y los data-attributes
 * definidos en product_detail.html.
 */
(function () {
    const app = document.querySelector("[data-product-app]");
    if (!app) return;

    const mainImage = app.querySelector("[data-product-image]");
    const selectedNameEl = app.querySelector("[data-selected-color-name]");
    const selectedColorInput = app.querySelector("[data-selected-color-input]");
    const swatches = app.querySelectorAll(".color-swatch");

    function selectColor(swatch) {
        const imageUrl = swatch.dataset.colorImage;
        const colorName = swatch.dataset.colorName;
        const colorId = swatch.dataset.colorId;

        swatches.forEach((s) => {
            s.classList.remove("color-swatch--active");
            s.setAttribute("aria-checked", "false");
        });
        swatch.classList.add("color-swatch--active");
        swatch.setAttribute("aria-checked", "true");

        if (selectedNameEl) selectedNameEl.textContent = colorName;
        if (selectedColorInput) selectedColorInput.value = colorId;

        if (mainImage && imageUrl) {
            mainImage.classList.add("is-swapping");
            window.setTimeout(() => {
                mainImage.src = imageUrl;
                mainImage.alt = colorName;
                mainImage.classList.remove("is-swapping");
            }, 150);
        }
    }

    swatches.forEach((swatch) => {
        swatch.addEventListener("click", () => selectColor(swatch));
    });
})();
