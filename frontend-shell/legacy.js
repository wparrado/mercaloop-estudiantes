// legacy.js — Lo único que queda del monolito viejo en el shell.
//
// Ya NO tiene ninguna referencia a Catálogo. Su único contacto con el
// micro-frontend remoto es un Custom Event del DOM — cero imports,
// cero estado compartido en memoria.

const state = {
  cart: [],
  profile: { name: "Ana Torres", email: "ana@correo.com" },
};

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

// El puente de comunicación completo entre los dos mundos: un solo
// listener de evento. Nada más.
document.addEventListener("catalog:add-to-cart", (e) => {
  state.cart.push(e.detail.product);
  renderCart();
});

renderCart();
renderProfile();
