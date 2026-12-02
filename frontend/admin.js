const $ = (id) => document.getElementById(id);
const user = JSON.parse(localStorage.getItem("user") || "null");

function show(text) {
  $("admin-message").textContent = text;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${user.token}` },
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Check the values you entered.");
  }
  return data;
}

const toBody = (f) => ({
  name: f.get("name"),
  description: f.get("description"),
  price: +f.get("price"),
  stock: +f.get("stock"),
  category: f.get("category") || "General",
  image_url: f.get("image_url") || "",
});

async function loadProducts() {
  const products = await api("/api/products");
  $("product-rows").innerHTML = products.map((p) => `
    <form class="row" data-id="${p.id}">
      <input name="name" value="${p.name}" required>
      <input name="description" value="${p.description}">
      <input name="price" type="number" step="0.01" min="0.01" value="${p.price}" required>
      <input name="stock" type="number" min="0" value="${p.stock}" required>
      <input name="category" value="${p.category}">
      <input name="image_url" value="${p.image_url}" placeholder="Image path, e.g. /images/keyboard.jpg">
      <button type="submit">Save</button>
    </form>`).join("");
}

async function loadOrders() {
  const orders = await api("/api/admin/orders");
  $("order-list").innerHTML = orders.length
    ? orders.map((o) => `<li><strong>Order #${o.id}</strong> - $${o.total.toFixed(2)} - ${o.customer} (${o.email})<br>
        ${o.items.map((i) => `${i.name} x ${i.quantity}`).join(", ")}</li>`).join("")
    : "<li>No orders yet.</li>";
}

$("product-rows").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api(`/api/products/${e.target.dataset.id}`, {
      method: "PUT",
      body: JSON.stringify(toBody(new FormData(e.target))),
    });
    show("Saved.");
  } catch (err) {
    show(err.message);
  }
});

$("add-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api("/api/products", { method: "POST", body: JSON.stringify(toBody(new FormData(e.target))) });
    e.target.reset();
    show("Product added.");
    loadProducts();
  } catch (err) {
    show(err.message);
  }
});

async function start() {
  if (!user) {
    show("Please log in on the store page first.");
    return;
  }
  try {
    await loadOrders(); // only works for the admin, others get "Admins only"
    $("admin-area").hidden = false;
    loadProducts();
  } catch (err) {
    show(err.message);
  }
}

start();