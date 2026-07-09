// catalog-remote.js — Micro-Frontend de Catálogo (extraído)
//
// Este script no importa nada del shell ni de Carrito/Perfil. Se monta
// en el contenedor que le dejen disponible, y cuando algo pasa (agregar
// al carrito), no llama a ninguna función de otro módulo — dispara un
// Custom Event del DOM y ya. Quien quiera escucharlo, lo escucha.
// Cero estado compartido, cero acoplamiento en memoria.

(function () {
  const products = [
    { sku: "PROD-001", name: "Teclado Mecánico", price: 189000 },
    { sku: "PROD-002", name: "Mouse Ergonómico", price: 79000 },
    { sku: "PROD-003", name: "Monitor 27\" 4K", price: 1250000 },
  ];

  const mount = document.getElementById("catalog-mount");
  if (!mount) {
    console.error("catalog-remote: no encontré #catalog-mount en el host");
    return;
  }

  mount.innerHTML =
    "<h2>Catálogo (Micro-Frontend remoto)</h2>" +
    products
      .map(
        (p) => `
    <div class="product">
      <span>${p.name} — $${p.price.toLocaleString("es-CO")}</span>
      <button data-sku="${p.sku}">Agregar</button>
    </div>`
      )
      .join("");

  mount.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sku = btn.dataset.sku;
      const product = products.find((p) => p.sku === sku);

      // El único punto de contacto con el resto del mundo: un evento.
      document.dispatchEvent(
        new CustomEvent("catalog:add-to-cart", { detail: { product } })
      );
    });
  });

  console.log("catalog-remote: montado de forma independiente ✅");
})();
