import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const dataFile = path.join(__dirname, "data", "store.json");
// В Docker и локально статика лежит рядом в /public
const publicDir = path.join(__dirname, "public");

const PORT = process.env.PORT || 4000;
const tokens = new Map(); // token -> userId
const emailTokens = new Map(); // emailToken -> userId (для подтверждения email)
const DISCOUNT_RATE = 0.1;
const DISCOUNT_PRICE = 499;
const USER_CONFIRM_STATUS = "completed";

// Мок функция отправки email
function sendEmail(to, subject, html) {
  console.log("=".repeat(60));
  console.log(`📧 EMAIL УВЕДОМЛЕНИЕ`);
  console.log(`Кому: ${to}`);
  console.log(`Тема: ${subject}`);
  console.log("-".repeat(60));
  console.log(html);
  console.log("=".repeat(60));
  // В реальном приложении здесь был бы вызов SMTP сервера
  // Например: await transporter.sendMail({ to, subject, html });
}

function sendOrderDeliveredEmail(email, order) {
  const subject = "Ваш заказ доставлен! 🎉";
  const html = `
    <h2>Здравствуйте!</h2>
    <p>Ваш заказ <strong>${order.id}</strong> успешно доставлен!</p>
    <p><strong>Статус доставки:</strong> ${order.deliveryStatus}</p>
    <p><strong>Сумма заказа:</strong> ${order.total} ₽</p>
    <p>Вы можете подтвердить получение заказа в личном кабинете.</p>
    <p>С уважением,<br>Команда Зелёной Аптеки</p>
  `;
  sendEmail(email, subject, html);
}

function sendEmailConfirmation(email, token) {
  const confirmUrl = `${process.env.BASE_URL || "http://localhost:4000"}/confirm-email.html?token=${token}`;
  const subject = "Подтвердите ваш email";
  const html = `
    <h2>Добро пожаловать в Зелёную Аптеку!</h2>
    <p>Для завершения регистрации подтвердите ваш email адрес.</p>
    <p><a href="${confirmUrl}" style="display: inline-block; padding: 12px 24px; background: #10b981; color: white; text-decoration: none; border-radius: 6px;">Подтвердить email</a></p>
    <p>Или скопируйте эту ссылку в браузер:</p>
    <p>${confirmUrl}</p>
    <p>С уважением,<br>Команда Зелёной Аптеки</p>
  `;
  sendEmail(email, subject, html);
}

const mime = {
  ".html": "text/html",
  ".css": "text/css",
  ".js": "application/javascript",
  ".json": "application/json",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp"
};

function readStore() {
  try {
    if (!fs.existsSync(dataFile)) {
      console.error(`File not found: ${dataFile}`);
      console.error(`Current dir: ${__dirname}`);
      throw new Error(`Файл данных не найден: ${dataFile}`);
    }
    const data = fs.readFileSync(dataFile, "utf8");
    if (!data || data.trim().length === 0) {
      throw new Error("Файл данных пуст");
    }
    const parsed = JSON.parse(data);
    if (!parsed.products || !Array.isArray(parsed.products)) {
      throw new Error("Неверная структура данных: отсутствует массив products");
    }
    if (!parsed.users || !Array.isArray(parsed.users)) {
      throw new Error("Неверная структура данных: отсутствует массив users");
    }
    
    // Создаем админа из переменных окружения если его нет
    ensureAdminUser(parsed);
    
    return parsed;
  } catch (err) {
    console.error("Error reading store.json:", err.message);
    console.error("File path:", dataFile);
    console.error("Stack:", err.stack);
    throw err;
  }
}

function ensureAdminUser(store) {
  const adminEmail = process.env.ADMIN_EMAIL;
  const adminPassword = process.env.ADMIN_PASSWORD;
  
  // Если переменные окружения установлены, создаем/обновляем админа
  if (adminEmail && adminPassword) {
    const existingAdmin = store.users.find(u => u.role === "admin");
    
    if (existingAdmin) {
      // Обновляем существующего админа
      if (existingAdmin.email !== adminEmail || existingAdmin.password !== adminPassword) {
        console.log(`🔐 Обновление админа из переменных окружения`);
        existingAdmin.email = adminEmail;
        existingAdmin.password = adminPassword;
        writeStore(store);
      }
    } else {
      // Создаем нового админа
      console.log(`🔐 Создание админа из переменных окружения: ${adminEmail}`);
      const newAdmin = {
        id: "admin",
        email: adminEmail,
        password: adminPassword,
        role: "admin",
        discountCard: true,
        emailVerified: true
      };
      store.users.push(newAdmin);
      writeStore(store);
    }
  }
}
function writeStore(store) {
  fs.writeFileSync(dataFile, JSON.stringify(store, null, 2));
}

function send(res, status, data, headers = {}) {
  const body = typeof data === "string" ? data : JSON.stringify(data);
  res.writeHead(status, { "Content-Type": "application/json", ...headers });
  res.end(body);
}

function notFound(res) {
  send(res, 404, { error: "Not found" });
}

function parseBody(req) {
  return new Promise((resolve) => {
    let body = "";
    req.on("data", (chunk) => (body += chunk));
    req.on("end", () => {
      try {
        resolve(body ? JSON.parse(body) : {});
      } catch {
        resolve({});
      }
    });
  });
}

function getToken(req) {
  const header = req.headers.authorization || "";
  const [, token] = header.split(" ");
  return token && tokens.has(token) ? token : null;
}

function serveStatic(req, res) {
  const urlPath = req.url === "/" ? "/index.html" : req.url;
  const filePath = path.join(publicDir, urlPath.split("?")[0]);
  
  console.log(`📄 Статический файл: ${urlPath} -> ${filePath}`);
  
  if (!filePath.startsWith(publicDir)) {
    console.error(`❌ Небезопасный путь: ${filePath}`);
    return notFound(res);
  }
  
  fs.readFile(filePath, (err, data) => {
    if (err) {
      console.error(`❌ Ошибка чтения файла ${filePath}:`, err.message);
      return notFound(res);
    }
    const ext = path.extname(filePath);
    const contentType = mime[ext] || "application/octet-stream";
    console.log(`✅ Отдаем файл: ${filePath} (${contentType})`);
    res.writeHead(200, { "Content-Type": contentType });
    res.end(data);
  });
}

function parseMultipart(buffer, boundary) {
  const parts = [];
  const partsRaw = buffer.toString("binary").split(`--${boundary}`);
  
  for (const part of partsRaw) {
    if (!part.trim() || part.trim() === "--") continue;
    const headerEnd = part.indexOf("\r\n\r\n");
    if (headerEnd === -1) continue;
    
    const headers = part.slice(0, headerEnd);
    const body = part.slice(headerEnd + 4);
    
    const nameMatch = headers.match(/name="([^"]+)"/);
    const fileMatch = headers.match(/filename="([^"]+)"/);
    
    if (fileMatch && nameMatch) {
      const filename = fileMatch[1];
      const fieldName = nameMatch[1];
      const dataEnd = body.lastIndexOf("\r\n");
      const fileData = Buffer.from(body.slice(0, dataEnd), "binary");
      parts.push({ field: fieldName, filename, data: fileData });
    }
  }
  
  return parts;
}

function withCors(res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization");
}

const server = http.createServer(async (req, res) => {
  try {
    // Логируем все запросы для отладки
    console.log(`${req.method} ${req.url} - ${new Date().toISOString()}`);
    
    withCors(res);
    if (req.method === "OPTIONS") {
      res.writeHead(204);
      res.end();
      return;
    }

    // Health check endpoint для Railway
    if (req.url === "/health" || req.url === "/api/health") {
      return send(res, 200, { status: "ok", port: PORT, timestamp: new Date().toISOString() });
    }

    if (req.url.startsWith("/api/")) {
      let store;
      try {
        store = readStore();
      } catch (err) {
        console.error("Error reading store:", err);
        return send(res, 500, { error: "Ошибка чтения данных" });
      }
      
      let url;
      try {
        url = new URL(req.url, `http://${req.headers.host}`);
      } catch (err) {
        return send(res, 400, { error: "Неверный URL" });
      }
      
      const segments = url.pathname.split("/").filter(Boolean); // api, resource, id
      const resource = segments[1];
      const id = segments[2];

    // AUTH LOGIN
    if (resource === "auth" && req.method === "POST") {
      const body = await parseBody(req);
      const user = store.users.find(
        (u) => u.email === body.email && u.password === body.password
      );
      if (!user) return send(res, 401, { error: "Неверные данные" });
      const token = Math.random().toString(36).slice(2);
      tokens.set(token, user.id);
      return send(res, 200, { token, role: user.role, email: user.email, discountCard: !!user.discountCard });
    }

    // AUTH REGISTER
    if (resource === "register" && req.method === "POST") {
      const body = await parseBody(req);
      if (!body.email || !body.password) return send(res, 400, { error: "Email и пароль обязательны" });
      if (store.users.some((u) => u.email === body.email)) return send(res, 409, { error: "Email уже зарегистрирован" });
      const newUser = { 
        id: crypto.randomUUID(), 
        email: body.email, 
        password: body.password, 
        role: "user", 
        discountCard: false,
        emailVerified: false
      };
      store.users.push(newUser);
      writeStore(store);
      
      // Генерируем токен для подтверждения email
      const emailToken = crypto.randomBytes(32).toString("hex");
      emailTokens.set(emailToken, newUser.id);
      
      // Отправляем email для подтверждения
      sendEmailConfirmation(body.email, emailToken);
      
      // Возвращаем токен авторизации, но пользователь должен подтвердить email
      const token = Math.random().toString(36).slice(2);
      tokens.set(token, newUser.id);
      return send(res, 201, { 
        token, 
        role: newUser.role, 
        email: newUser.email, 
        discountCard: false,
        emailVerified: false,
        message: "На ваш email отправлено письмо для подтверждения"
      });
    }

    // EMAIL CONFIRMATION
    if (resource === "confirm-email" && req.method === "POST") {
      const body = await parseBody(req);
      const emailToken = body.token;
      if (!emailToken || !emailTokens.has(emailToken)) {
        return send(res, 400, { error: "Неверный токен подтверждения" });
      }
      const userId = emailTokens.get(emailToken);
      const user = store.users.find((u) => u.id === userId);
      if (!user) return send(res, 404, { error: "Пользователь не найден" });
      user.emailVerified = true;
      emailTokens.delete(emailToken);
      writeStore(store);
      return send(res, 200, { message: "Email успешно подтверждён" });
    }

    // CURRENT USER
    if (resource === "me" && req.method === "GET") {
      const token = getToken(req);
      if (!token) return send(res, 401, { error: "Требуется вход" });
      const user = store.users.find((u) => u.id === tokens.get(token));
      if (!user) return send(res, 401, { error: "Сессия невалидна" });
      return send(res, 200, { email: user.email, role: user.role, discountCard: !!user.discountCard });
    }

    // PRODUCTS
    if (resource === "products") {
      if (req.method === "GET") {
        if (id) {
          const product = store.products.find((p) => p.id === id);
          return product ? send(res, 200, product) : notFound(res);
        }
        return send(res, 200, store.products);
      }

      const token = getToken(req);
      const userId = token ? tokens.get(token) : null;
      const user = store.users.find((u) => u.id === userId);
      if (!user || user.role !== "admin") {
        return send(res, 403, { error: "Требуется админ" });
      }

      if (req.method === "POST") {
        const body = await parseBody(req);
        const newProd = { ...body, id: body.id || crypto.randomUUID() };
        store.products.push(newProd);
        writeStore(store);
        return send(res, 201, newProd);
      }

      if (req.method === "PUT" && id) {
        const body = await parseBody(req);
        const idx = store.products.findIndex((p) => p.id === id);
        if (idx === -1) return notFound(res);
        store.products[idx] = { ...store.products[idx], ...body, id };
        writeStore(store);
        return send(res, 200, store.products[idx]);
      }

      if (req.method === "DELETE" && id) {
        const idx = store.products.findIndex((p) => p.id === id);
        if (idx === -1) return notFound(res);
        store.products.splice(idx, 1);
        writeStore(store);
        return send(res, 204, "");
      }
    }

    // ORDERS
    if (resource === "orders") {
      if (req.method === "GET" && id) {
        const token = getToken(req);
        if (!token) return send(res, 401, { error: "Требуется вход" });
        const userId = tokens.get(token);
        const user = store.users.find((u) => u.id === userId);
        const order = store.orders.find((o) => o.id === id);
        if (!order) return notFound(res);
        if (user.role !== "admin" && order.userId !== userId) return send(res, 403, { error: "Нет доступа" });
        return send(res, 200, order);
      }

      if (req.method === "GET") {
        const token = getToken(req);
        if (!token) return send(res, 401, { error: "Требуется вход" });
        const userId = tokens.get(token);
        const user = store.users.find((u) => u.id === userId);
        const list =
          user?.role === "admin"
            ? store.orders
            : store.orders.filter((o) => o.userId === userId);
        return send(res, 200, list);
      }

      if (req.method === "POST") {
        const body = await parseBody(req);
        const token = getToken(req);
        const userId = token ? tokens.get(token) : "guest";
        const user = store.users.find((u) => u.id === userId);
        const hasDiscount = user?.discountCard;
        const discount = hasDiscount ? DISCOUNT_RATE : 0;
        const totalRaw = body.total || 0;
        const total = Math.round(totalRaw * (1 - discount));
        const order = {
          id: `ord-${Date.now()}`,
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
          items: body.items || [],
          contact: body.contact || {},
          status: "new",
          deliveryStatus: body.deliveryStatus || "Готовится к отправке",
          total,
          discountApplied: discount > 0,
          userId
        };
        // обновляем счетчики заказов товаров
        order.items.forEach((it) => {
          const prod = store.products.find((p) => p.id === it.id);
          if (prod) {
            prod.orderCount = (prod.orderCount || 0) + (it.qty || 1);
          }
        });
        store.orders.push(order);
        writeStore(store);
        return send(res, 201, order);
      }

      if (req.method === "PUT" && id) {
        const token = getToken(req);
        if (!token) return send(res, 401, { error: "Требуется вход" });
        const userId = tokens.get(token);
        const user = store.users.find((u) => u.id === userId);
        const body = await parseBody(req);
        const order = store.orders.find((o) => o.id === id);
        if (!order) return notFound(res);
        // пользователь может подтвердить доставку только своего заказа
        if (user && user.role !== "admin") {
          if (order.userId !== userId) return send(res, 403, { error: "Нет доступа" });
          if (body.confirm && order.status === "delivered") {
            order.status = USER_CONFIRM_STATUS;
            order.deliveryStatus = body.deliveryStatus || "Получено";
            order.updatedAt = new Date().toISOString();
            writeStore(store);
            return send(res, 200, order);
          }
          return send(res, 403, { error: "Нет доступа" });
        }
        // админ
        if (!user || user.role !== "admin") return send(res, 403, { error: "Требуется админ" });
        const oldStatus = order.status;
        if (body.status) order.status = body.status;
        if (body.deliveryStatus) order.deliveryStatus = body.deliveryStatus;
        order.updatedAt = new Date().toISOString();
        
        // Отправляем уведомление если статус изменился на "delivered"
        if (oldStatus !== "delivered" && order.status === "delivered") {
          const orderUser = store.users.find((u) => u.id === order.userId);
          if (orderUser && orderUser.email) {
            sendOrderDeliveredEmail(orderUser.email, order);
          }
        }
        
        writeStore(store);
        return send(res, 200, order);
      }
    }

    // DISCOUNT CARD
    if (resource === "discount" && id === "purchase" && req.method === "POST") {
      const token = getToken(req);
      if (!token) return send(res, 401, { error: "Требуется вход" });
      const user = store.users.find((u) => u.id === tokens.get(token));
      if (!user) return send(res, 401, { error: "Сессия невалидна" });
      if (user.discountCard) return send(res, 409, { error: "Карта уже активна" });
      user.discountCard = true;
      writeStore(store);
      return send(res, 200, { success: true, discountRate: DISCOUNT_RATE, price: DISCOUNT_PRICE });
    }

    // UPLOAD IMAGE
    if (resource === "upload" && req.method === "POST") {
      const token = getToken(req);
      const userId = token ? tokens.get(token) : null;
      const user = store.users.find((u) => u.id === userId);
      if (!user || user.role !== "admin") {
        return send(res, 403, { error: "Требуется админ" });
      }
      
      const contentType = req.headers["content-type"] || "";
      if (!contentType.includes("multipart/form-data")) {
        return send(res, 400, { error: "Expected multipart/form-data" });
      }
      
      const boundary = contentType.split("boundary=")[1];
      if (!boundary) return send(res, 400, { error: "No boundary" });
      
      const chunks = [];
      req.on("data", (chunk) => chunks.push(chunk));
      req.on("end", () => {
        try {
          const buffer = Buffer.concat(chunks);
          const parts = parseMultipart(buffer, boundary);
          const filePart = parts.find(p => p.filename);
          
          if (!filePart || !filePart.filename) {
            return send(res, 400, { error: "No file uploaded" });
          }
          
          const ext = path.extname(filePart.filename).toLowerCase();
          if (![".jpg", ".jpeg", ".png", ".webp", ".gif"].includes(ext)) {
            return send(res, 400, { error: "Invalid format. Use JPG, PNG, WEBP or GIF" });
          }
          
          const uploadDir = path.join(__dirname, "public", "uploads");
          if (!fs.existsSync(uploadDir)) fs.mkdirSync(uploadDir, { recursive: true });
          
          const uniqueName = `${Date.now()}-${crypto.randomBytes(8).toString("hex")}${ext}`;
          const filePath = path.join(uploadDir, uniqueName);
          fs.writeFileSync(filePath, filePart.data);
          
          const imageUrl = `/uploads/${uniqueName}`;
          return send(res, 200, { url: imageUrl });
        } catch (err) {
          return send(res, 500, { error: err.message });
        }
      });
      return;
    }

    // PAYMENTS (mock)
    if (resource === "payments" && id === "checkout" && req.method === "POST") {
      const body = await parseBody(req);
      return send(res, 200, {
        status: "success",
        amount: body.amount,
        paymentId: `pay-${Date.now()}`
      });
    }

    return notFound(res);
    }

    serveStatic(req, res);
  } catch (err) {
    console.error("Server error:", err);
    try {
      send(res, 500, { error: "Внутренняя ошибка сервера" });
    } catch {
      // Если не удалось отправить ответ, просто закрываем соединение
      res.destroy();
    }
  }
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`✅ Сервер запущен на порту ${PORT}`);
  console.log(`📁 Рабочая директория: ${__dirname}`);
  console.log(`📁 Данные: ${dataFile}`);
  console.log(`📁 Статика: ${publicDir}`);
  console.log(`🌐 API и статика доступны на http://0.0.0.0:${PORT}`);
  
  // Проверяем что файлы существуют
  try {
    if (fs.existsSync(dataFile)) {
      console.log(`✅ Файл данных существует`);
    } else {
      console.error(`❌ Файл данных не найден: ${dataFile}`);
    }
    if (fs.existsSync(publicDir)) {
      console.log(`✅ Папка статики существует`);
      const files = fs.readdirSync(publicDir);
      console.log(`📄 Файлов в public: ${files.length}`);
    } else {
      console.error(`❌ Папка статики не найдена: ${publicDir}`);
    }
  } catch (err) {
    console.error(`❌ Ошибка проверки файлов:`, err.message);
  }
});

server.on('error', (err) => {
  console.error('❌ Ошибка сервера:', err);
  process.exit(1);
});

