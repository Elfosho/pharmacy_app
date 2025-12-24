const CART_KEY = "cart";

function normalizeQty(qty) {
  const n = Number(qty);
  if (!Number.isFinite(n)) return 0;
  return Math.trunc(n);
}

export function loadCart() {
  try {
    const raw = JSON.parse(localStorage.getItem(CART_KEY)) || [];
    if (!Array.isArray(raw)) return [];
    return raw
      .map((c) => ({ id: c?.id, qty: normalizeQty(c?.qty) }))
      .filter((c) => typeof c.id === "string" && c.id && c.qty > 0);
  } catch {
    return [];
  }
}

export function saveCart(cart) {
  localStorage.setItem(CART_KEY, JSON.stringify(cart));
}

export function addToCart(id, qty = 1) {
  const cart = loadCart();
  const safeQty = normalizeQty(qty) || 1;
  const item = cart.find((c) => c.id === id);
  if (item) item.qty = normalizeQty(item.qty) + safeQty;
  else cart.push({ id, qty: safeQty });
  saveCart(cart);
  // Update badge counter
  import("/js/common.js").then(m => m.updateCartBadge());
  return cart;
}

export function updateQty(id, qty) {
  let cart = loadCart();
  const safeQty = normalizeQty(qty);
  cart = cart.map((c) => (c.id === id ? { ...c, qty: safeQty } : c)).filter((c) => c.qty > 0);
  saveCart(cart);
  // Update badge counter
  import("/js/common.js").then(m => m.updateCartBadge());
  return cart;
}

export function clearCart() {
  saveCart([]);
  // Update badge counter
  import("/js/common.js").then(m => m.updateCartBadge());
}

