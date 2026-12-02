let products = [];
let cart = JSON.parse(localStorage.getItem("cart") || "{}"); // { productId: quantity }

const $ = (id) => document.getElementById(id);

async function loadProducts() {
  const res = await fetch("/api/products");
  products = await res.json();
  fillCategories();
  renderProducts();
  renderCart();
}

function renderProducts() {
  const term = $("search").value.toLowerCase();
  const category = $("category").value;
  const shown = products.filter((p) =>
    p.name.toLowerCase().includes(term) && (!category || p.category === category));
  $("products").innerHTML = shown.length ? shown.map((p) => `
    <article class="card">
      ${p.image_url
        ? `<img class="thumb" src="${p.image_url}" alt="${p.name}">`
        : `<div class="thumb placeholder">${p.name[0]}</div>`}
      <h3>${p.name}</h3>
      <p>${p.description}</p>
      <small class="tag">${p.category}</small>
      <span class="price">$${p.price.toFixed(2)}</span>
      <button data-add="${p.id}" ${p.stock === 0 ? "disabled" : ""}>
        ${p.stock === 0 ? "Out of stock" : "Add to cart"}
      </button>
    </article>`).join("") : "<p>No products found.</p>";
}

function fillCategories() {
  const select = $("category");
  const current = select.value;
  const names = [...new Set(products.map((p) => p.category))].sort();
  select.innerHTML = `<option value="">All categories</option>` +
    names.map((c) => `<option value="${c}">${c}</option>`).join("");
  select.value = current;
}

function saveCart() {
  localStorage.setItem("cart", JSON.stringify(cart));
  renderCart();
}

function renderCart() {
  let total = 0, count = 0;
  $("cart-items").innerHTML = Object.entries(cart).map(([id, qty]) => {
    const p = products.find((x) => x.id == id);
    if (!p) return "";
    total += p.price * qty;
    count += qty;
    return `<li>
      <span>${p.name}</span>
      <span class="qty">
        <button data-dec="${id}">-</button> ${qty} <button data-inc="${id}">+</button>
      </span>
      <span>$${(p.price * qty).toFixed(2)}</span>
    </li>`;
  }).join("");
  $("cart-total").textContent = total.toFixed(2);
  $("cart-count").textContent = count;
}

document.addEventListener("click", (e) => {
  const { add, inc, dec } = e.target.dataset;
  if (add || inc) {
    const id = add || inc;
    cart[id] = (cart[id] || 0) + 1;
    saveCart();
  } else if (dec) {
    cart[dec] = (cart[dec] || 0) - 1;
    if (cart[dec] <= 0) delete cart[dec];
    saveCart();
  }
});

$("cart-btn").addEventListener("click", () => { $("cart").hidden = !$("cart").hidden; });

$("checkout").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = new FormData(e.target);
  const items = Object.entries(cart).map(([id, quantity]) => ({ product_id: +id, quantity }));
  if (!items.length) { $("message").textContent = "Your cart is empty."; return; }
  if (!user) { $("message").textContent = "Please log in to place an order."; return; }
  const res = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${user.token}` },
    body: JSON.stringify({ customer_name: form.get("name"), email: form.get("email"), items }),
  });
  const data = await res.json();
  if (res.ok) {
    $("message").textContent = `Order #${data.order_id} placed. Total $${data.total.toFixed(2)}.`;
    cart = {};
    saveCart();
    e.target.reset();
    loadProducts();
  } else {
    $("message").textContent = data.detail || "Could not place the order.";
  }
});
$("search").addEventListener("input", renderProducts);
$("category").addEventListener("change", renderProducts);
let user = JSON.parse(localStorage.getItem("user") || "null");

function renderAuth() {
  $("auth-btn").textContent = user ? `Log out (${user.name})` : "Log in";
  $("admin-link").hidden = !(user && user.is_admin);
}

async function sendAuth(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return { ok: res.ok, data: await res.json() };
}

async function login(email, password) {
  const { ok, data } = await sendAuth("/api/login", { email, password });
  if (!ok) {
    $("auth-message").textContent = data.detail || "Login failed.";
    return;
  }
  user = { token: data.token, name: data.name, is_admin: data.is_admin };
  localStorage.setItem("user", JSON.stringify(user));
  $("auth-message").textContent = "";
  $("auth").hidden = true;
  renderAuth();
}

$("auth-btn").addEventListener("click", () => {
  if (user) {
    user = null;
    localStorage.removeItem("user");
    renderAuth();
  } else {
    $("auth").hidden = !$("auth").hidden;
  }
});

$("auth-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  login(f.get("email"), f.get("password"));
});

$("signup-btn").addEventListener("click", async () => {
  const f = new FormData($("auth-form"));
  const { ok, data } = await sendAuth("/api/signup", {
    name: f.get("name"),
    email: f.get("email"),
    password: f.get("password"),
  });
  if (!ok) {
    $("auth-message").textContent = Array.isArray(data.detail)
      ? "Enter your name, a valid email and a password of 6+ characters."
      : data.detail;
    return;
  }
  await login(f.get("email"), f.get("password"));
});
$("orders-btn").addEventListener("click", async () => {
  if (!user) {
    $("auth").hidden = false;
    return;
  }
  $("cart").hidden = true;
  $("orders").hidden = !$("orders").hidden;
  if ($("orders").hidden) return;

  const res = await fetch("/api/my-orders", {
    headers: { Authorization: `Bearer ${user.token}` },
  });
  const data = await res.json();
  if (!res.ok) {
    $("orders-list").innerHTML = `<li>${data.detail || "Could not load orders."}</li>`;
    return;
  }
  $("orders-list").innerHTML = data.length
    ? data.map((o) => `<li><strong>Order #${o.id}</strong> - $${o.total.toFixed(2)}<br>
        ${o.items.map((i) => `${i.name} x ${i.quantity}`).join(", ")}</li>`).join("")
    : "<li>No orders yet.</li>";
});

renderAuth();
loadProducts();
