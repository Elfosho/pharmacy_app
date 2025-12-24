export function renderProducts(container, products, { onAdd, linkToProduct = true } = {}) {
  container.innerHTML = "";
  if (!products.length) {
    container.innerHTML = "<p>Ничего не найдено</p>";
    return;
  }
  products.forEach((p) => {
    const card = document.createElement("div");
    card.className = "card product";
    card.innerHTML = `
      <img class="product__img" src="${p.image}" alt="${p.name}">
      <div class="product__content">
        <div class="product__meta">
          <span class="badge">${p.category}</span>
          <span>${p.stock > 0 ? "В наличии" : "Нет на складе"}</span>
        </div>
        <h3 class="product__title">${linkToProduct ? `<a href="/product.html?id=${p.id}">${p.name}</a>` : p.name}</h3>
        <p class="product__desc">${p.desc}</p>
        <div class="product__meta">
          <div class="price">${p.price} ₽</div>
          <div class="product__tags">${p.tags?.map((t) => `<span class="badge">${t}</span>`).join("") || ""}</div>
        </div>
        <div class="product__actions">
          <button class="btn btn-primary" data-add="${p.id}" ${p.stock ? "" : "disabled"}>В корзину</button>
        </div>
      </div>
    `;
    card.querySelector("[data-add]").addEventListener("click", () => onAdd?.(p.id));
    container.append(card);
  });
}

export function formatCurrency(num) {
  return `${num.toLocaleString("ru-RU")} ₽`;
}

export function qs(id) {
  return document.getElementById(id);
}

// Loader
export function showLoader() {
  let loader = document.getElementById("page-loader");
  if (!loader) {
    loader = document.createElement("div");
    loader.id = "page-loader";
    loader.className = "loader";
    loader.innerHTML = '<div class="spinner"></div>';
    document.body.appendChild(loader);
  }
  loader.classList.add("active");
}

export function hideLoader() {
  const loader = document.getElementById("page-loader");
  if (loader) {
    loader.classList.remove("active");
    setTimeout(() => loader.remove(), 300);
  }
}

// Cart badge counter
export function updateCartBadge() {
  const cart = JSON.parse(localStorage.getItem("cart") || "[]");
  const total = cart.reduce((sum, item) => sum + item.qty, 0);
  const badges = document.querySelectorAll(".cart-badge");
  badges.forEach(badge => {
    if (total > 0) {
      badge.textContent = total > 99 ? "99+" : total;
      badge.style.display = "flex";
    } else {
      badge.style.display = "none";
    }
  });
}

// Initialize cart badge on page load
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", updateCartBadge);
} else {
  updateCartBadge();
}

// Notifications system
export function showNotification(message, type = "info", duration = 5000) {
  // Создаем контейнер для уведомлений если его нет
  let container = document.getElementById("notifications-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "notifications-container";
    container.style.cssText = `
      position: fixed;
      top: 20px;
      right: 20px;
      z-index: 10000;
      display: flex;
      flex-direction: column;
      gap: 10px;
      max-width: 400px;
    `;
    document.body.appendChild(container);
  }

  const notification = document.createElement("div");
  notification.style.cssText = `
    background: ${type === "success" ? "#10b981" : type === "error" ? "#ef4444" : "#3b82f6"};
    color: white;
    padding: 16px 20px;
    border-radius: 8px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    animation: slideIn 0.3s ease-out;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 12px;
  `;
  
  notification.innerHTML = `
    <span style="font-size: 20px;">${type === "success" ? "✓" : type === "error" ? "✕" : "ℹ"}</span>
    <span style="flex: 1;">${message}</span>
    <span style="cursor: pointer; font-size: 20px; opacity: 0.8;">×</span>
  `;

  const closeBtn = notification.querySelector("span:last-child");
  const close = () => {
    notification.style.animation = "slideOut 0.3s ease-out";
    setTimeout(() => notification.remove(), 300);
  };
  
  closeBtn.addEventListener("click", close);
  notification.addEventListener("click", (e) => {
    if (e.target === closeBtn || e.target === closeBtn.parentElement) return;
    window.location.href = "/orders.html";
  });

  container.appendChild(notification);

  setTimeout(close, duration);

  // Добавляем стили для анимаций если их еще нет
  if (!document.getElementById("notification-styles")) {
    const style = document.createElement("style");
    style.id = "notification-styles";
    style.textContent = `
      @keyframes slideIn {
        from {
          transform: translateX(100%);
          opacity: 0;
        }
        to {
          transform: translateX(0);
          opacity: 1;
        }
      }
      @keyframes slideOut {
        from {
          transform: translateX(0);
          opacity: 1;
        }
        to {
          transform: translateX(100%);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
  }
}

// Browser notifications (requires permission)
export async function requestNotificationPermission() {
  if (!("Notification" in window)) {
    return false;
  }
  
  if (Notification.permission === "granted") {
    return true;
  }
  
  if (Notification.permission !== "denied") {
    const permission = await Notification.requestPermission();
    return permission === "granted";
  }
  
  return false;
}

export function showBrowserNotification(title, options = {}) {
  if (!("Notification" in window) || Notification.permission !== "granted") {
    return;
  }
  
  const notification = new Notification(title, {
    icon: "/favicon.ico",
    badge: "/favicon.ico",
    ...options
  });
  
  notification.onclick = () => {
    window.focus();
    if (options.url) {
      window.location.href = options.url;
    }
    notification.close();
  };
  
  return notification;
}

// Check for new delivered orders
export async function checkDeliveredOrders(OrdersAPI, lastCheckTime) {
  try {
    const orders = await OrdersAPI.list();
    const deliveredOrders = orders.filter(o => {
      if (o.status !== "delivered") return false;
      const orderTime = new Date(o.updatedAt || o.createdAt).getTime();
      return orderTime > lastCheckTime;
    });
    
    return deliveredOrders;
  } catch (err) {
    console.error("Error checking orders:", err);
    return [];
  }
}

// Page transition animations
document.addEventListener("DOMContentLoaded", () => {
  // Add fade-in animation to main content
  const main = document.querySelector("main");
  if (main) {
    main.classList.add("fade-up");
  }
  
  // Add smooth transitions to links
  document.querySelectorAll("a[href^='/']").forEach(link => {
    link.addEventListener("click", (e) => {
      const href = link.getAttribute("href");
      if (href && !href.startsWith("#") && !link.hasAttribute("target")) {
        e.preventDefault();
        showLoader();
        setTimeout(() => {
          window.location.href = href;
        }, 200);
      }
    });
  });
});

