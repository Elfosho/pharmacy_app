// Обновление навигации в зависимости от роли пользователя
import { AuthAPI } from "/js/api.js";

export function updateNavigation() {
  const token = localStorage.getItem("token");
  const userStr = localStorage.getItem("user");
  let user = null;
  
  try {
    user = userStr ? JSON.parse(userStr) : null;
  } catch (e) {
    user = null;
  }
  
  // Отладка (временно)
  if (token) {
    console.log("🔍 Обновление навигации:", { 
      hasToken: !!token, 
      user, 
      role: user?.role,
      isAdmin: user?.role === "admin"
    });
  }
  
  const nav = document.querySelector(".nav");
  if (!nav) {
    console.warn("⚠️ Навигация не найдена");
    return;
  }
  
  // Находим и удаляем динамические ссылки (вход, регистрация, админка, выход, заказы)
  const linksToRemove = [];
  nav.querySelectorAll("a").forEach(link => {
    const href = link.getAttribute("href");
    const text = link.textContent.trim();
    if (href && (
      href.includes("admin") || 
      href.includes("login") || 
      href.includes("register") ||
      (href.includes("orders") && !link.classList.contains("cart-link")) ||
      text === "Выйти" ||
      text === "Вход" ||
      text === "Регистрация" ||
      text === "Админка" ||
      text === "Мои заказы"
    )) {
      // Сохраняем только статические ссылки (Каталог, Корзина, Главная)
      if (!href.includes("catalog") && !href.includes("cart") && !href.includes("index.html")) {
        linksToRemove.push(link);
      }
    }
  });
  
  linksToRemove.forEach(link => link.remove());
  
  if (token && user) {
    // Пользователь авторизован
    // Ссылка на заказы (для всех авторизованных)
    const ordersLink = document.createElement("a");
    ordersLink.href = "/orders.html";
    ordersLink.textContent = "Мои заказы";
    nav.appendChild(ordersLink);
    
    // Показываем ссылку на админку для администратора
    // Проверяем роль строго
    if (user.role === "admin") {
      console.log("✅ Добавляем ссылку на админку");
      const adminLink = document.createElement("a");
      adminLink.href = "/admin.html";
      adminLink.textContent = "Админка";
      nav.appendChild(adminLink);
    } else {
      console.log("❌ Пользователь не админ, роль:", user.role);
    }
    
    // Кнопка выхода
    const logoutLink = document.createElement("a");
    logoutLink.href = "#";
    logoutLink.textContent = "Выйти";
    logoutLink.addEventListener("click", (e) => {
      e.preventDefault();
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/index.html";
    });
    nav.appendChild(logoutLink);
  } else {
    // Пользователь не авторизован
    const loginLink = document.createElement("a");
    loginLink.href = "/login.html";
    loginLink.textContent = "Вход";
    nav.appendChild(loginLink);
    
    const registerLink = document.createElement("a");
    registerLink.href = "/register.html";
    registerLink.textContent = "Регистрация";
    nav.appendChild(registerLink);
  }
  
}

// Обновление информации о пользователе (опционально, для синхронизации)
async function updateUserInfo() {
  const token = localStorage.getItem("token");
  if (!token) return;
  
  try {
    const userData = await AuthAPI.me();
    const user = {
      email: userData.email,
      role: userData.role,
      discountCard: userData.discountCard
    };
    const oldUserStr = localStorage.getItem("user");
    const oldUser = oldUserStr ? JSON.parse(oldUserStr) : null;
    
    localStorage.setItem("user", JSON.stringify(user));
    
    // Всегда обновляем меню после получения данных с сервера
    updateNavigation();
  } catch (err) {
    // Если токен невалиден, очищаем сессию
    console.error("Ошибка обновления информации о пользователе:", err);
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    updateNavigation();
  }
}

// Делаем функцию доступной глобально для вызова из других скриптов
window.updateNavigation = updateNavigation;

// Обновляем навигацию при загрузке страницы
function initNavigation() {
  updateNavigation();
  // Обновляем информацию о пользователе после загрузки для синхронизации с сервером
  const token = localStorage.getItem("token");
  if (token) {
    // Небольшая задержка чтобы убедиться что страница загрузилась
    setTimeout(() => {
      updateUserInfo();
    }, 100);
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initNavigation);
} else {
  // Если страница уже загружена, выполняем сразу
  initNavigation();
}

// Также обновляем после небольшой задержки на случай если что-то загружается асинхронно
setTimeout(() => {
  const token = localStorage.getItem("token");
  if (token) {
    updateNavigation();
  }
}, 500);

// Обновляем при изменении localStorage (если пользователь вошел/вышел в другой вкладке)
window.addEventListener("storage", () => {
  updateNavigation();
});
