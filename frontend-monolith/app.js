// app.js — El Monolito en el Navegador
//
// Catálogo, Carrito y Perfil viven en el mismo archivo y comparten
// directamente el mismo objeto `state`. No hay ninguna frontera:
// addToCart() (lógica de "catálogo") llama directamente a renderCart()
// (lógica de "carrito"). Cambiar cualquiera de las dos secciones
// arriesga romper la otra, y ambas se publican siempre juntas porque
// son el mismo archivo.

const state = {
  products: [
    { sku: "PROD-001", name: "Teclado Mecánico", price: 189000 },
    { sku: "PROD-002", name: "Mouse Ergonómico", price: 79000 },
    { sku: "PROD-003", name: "Monitor 27\" 4K", price: 1250000 },
  ],
  cart: [],
  profile: { name: "Ana Torres", email: "ana@correo.com" },
};

function renderCatalog() {
  const el = document.getElementById("catalog");
  el.innerHTML =
    "<h2>Catálogo</h2>" +
    state.products
      .map(
        (p) => `
    <div class="product">
      <span>${p.name} — $${p.price.toLocaleString("es-CO")}</span>
      <button onclick="addToCart('${p.sku}')">Agregar</button>
    </div>`
      )
      .join("");
}

function addToCart(sku) {
  // Mutación directa del MISMO objeto que lee el Carrito, y llamada
  // directa a la función de render de otra "sección" del negocio.
  const product = state.products.find((p) => p.sku === sku);
  state.cart.push(product);
  renderCart();
}

function renderCart() {
  const el = document.getElementById("cart");
  const total = state.cart.reduce((sum, p) => sum + p.price, 0);
  el.innerHTML =
    "<h2>Carrito</h2>" +
    (state.cart.length === 0
      ? "<p>Vacío</p>"
      : state.cart.map((p) => `<div>${p.name}</div>`).join("")) +
    `<p><b>Total: $${total.toLocaleString("es-CO")}</b></p>`;
}

function renderProfile() {
  const el = document.getElementById("profile");
  el.innerHTML = `<h2>Perfil</h2><p>${state.profile.name} (${state.profile.email})</p>`;
}

renderCatalog();
renderCart();
renderProfile();
