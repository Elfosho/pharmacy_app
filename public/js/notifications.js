// Система уведомлений о доставленных заказах
import { OrdersAPI } from "/js/api.js";
import { showNotification, requestNotificationPermission, showBrowserNotification } from "/js/common.js";

let checkInterval = null;
let lastCheckTime = parseInt(localStorage.getItem("lastOrderCheck") || Date.now().toString());

export function startOrderNotifications() {
  // Запрашиваем разрешение на браузерные уведомления
  requestNotificationPermission();
  
  // Проверяем сразу при загрузке
  checkDeliveredOrders();
  
  // Проверяем каждые 30 секунд
  checkInterval = setInterval(checkDeliveredOrders, 30000);
}

export function stopOrderNotifications() {
  if (checkInterval) {
    clearInterval(checkInterval);
    checkInterval = null;
  }
}

async function checkDeliveredOrders() {
  try {
    const token = localStorage.getItem("token");
    if (!token) {
      stopOrderNotifications();
      return;
    }
    
    const orders = await OrdersAPI.list();
    const deliveredOrders = orders.filter(o => {
      if (o.status !== "delivered") return false;
      const orderTime = new Date(o.updatedAt || o.createdAt).getTime();
      return orderTime > lastCheckTime;
    });
    
    if (deliveredOrders.length > 0) {
      deliveredOrders.forEach(order => {
        showNotification(
          `Ваш заказ ${order.id} доставлен! Нажмите, чтобы посмотреть детали.`, 
          "success", 
          10000
        );
        
        showBrowserNotification("Заказ доставлен! 🎉", {
          body: `Заказ ${order.id} готов к получению`,
          url: "/orders.html"
        });
      });
      
      lastCheckTime = Date.now();
      localStorage.setItem("lastOrderCheck", lastCheckTime.toString());
    }
  } catch (err) {
    console.error("Error checking orders:", err);
  }
}

// Автоматически запускаем проверку если пользователь авторизован
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => {
    if (localStorage.getItem("token")) {
      startOrderNotifications();
    }
  });
} else {
  if (localStorage.getItem("token")) {
    startOrderNotifications();
  }
}

// Останавливаем проверку при выходе
window.addEventListener("beforeunload", stopOrderNotifications);



