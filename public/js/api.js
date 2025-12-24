const API_BASE = window.location.origin;

async function api(path, options = {}) {
  const token = localStorage.getItem("token");
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}/api${path}`, { ...options, headers });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error || res.statusText);
  return res.json().catch(() => ({}));
}

export const ProductsAPI = {
  list: () => api("/products"),
  get: (id) => api(`/products/${encodeURIComponent(id)}`),
  create: (data) => api("/products", { method: "POST", body: JSON.stringify(data) }),
  update: (id, data) => api(`/products/${encodeURIComponent(id)}`, { method: "PUT", body: JSON.stringify(data) }),
  remove: (id) => api(`/products/${encodeURIComponent(id)}`, { method: "DELETE" })
};

export const AuthAPI = {
  login: (email, password) => api("/auth", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (email, password) => api("/register", { method: "POST", body: JSON.stringify({ email, password }) }),
  confirmEmail: (token) => api("/confirm-email", { method: "POST", body: JSON.stringify({ token }) }),
  me: () => api("/me")
};

export const OrdersAPI = {
  list: () => api("/orders"),
  get: (id) => api(`/orders/${id}`),
  create: (data) => api("/orders", { method: "POST", body: JSON.stringify(data) }),
  updateStatus: (id, data) => api(`/orders/${id}`, { method: "PUT", body: JSON.stringify(data) })
};

export const PaymentsAPI = {
  checkout: (amount) => api("/payments/checkout", { method: "POST", body: JSON.stringify({ amount }) })
};

export const DiscountAPI = {
  purchase: () => api("/discount/purchase", { method: "POST" })
};

export function requireAuth(role) {
  const token = localStorage.getItem("token");
  const user = JSON.parse(localStorage.getItem("user") || "{}");
  if (!token || (role && user.role !== role)) {
    window.location.href = "/login.html";
  }
  return user;
}

export function setSession(token, user) {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
  console.log("💾 Сессия сохранена:", { token: token.substring(0, 10) + "...", user });
}

export function clearSession() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

