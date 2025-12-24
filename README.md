 # 🌿 Pharmacy App — «Зелёная Аптека»
 
 ![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
 ![FastAPI](https://img.shields.io/badge/FastAPI-009688)
 ![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
 
 Веб‑приложение онлайн‑аптеки.
 
 - **Backend:** FastAPI
 - **Frontend:** статические HTML/CSS/JS страницы (`public/`)
 - **Данные:** `server/data/store.json` (JSON‑хранилище)
 - **Картинки:** `public/uploads/` (раздаются как `/uploads/...`)
 - **Деплой:** Docker + Railway (с persistent volumes)
 
 ---
 
 ## ✨ Возможности
 
 - Каталог товаров, карточка товара
 - Корзина (через `localStorage`)
 - Оформление заказа
 - История заказов пользователя
 - Админ‑панель: управление товарами и статусами заказов
 - Загрузка изображений
 - Авторизация по Bearer‑токену
 
 ---
 
 ## 🗂 Структура
 
 ```
 .
 ├── fastapi_app/           # backend
 ├── public/                # фронт (статические страницы)
 ├── server/data/store.json # данные приложения
 ├── Dockerfile
 ├── railway.toml
 └── README.md
 ```
 
 ---
 
 ## 🔐 Переменные окружения
 
 - `PORT` — порт сервера (Railway задаёт автоматически)
 - `BASE_URL` — базовый URL приложения
 - `ADMIN_EMAIL`, `ADMIN_PASSWORD` — автосоздание админа при первом запуске
 
 ---
 
 ## 🚀 Локальный запуск
 
 ```bash
 pip install -r fastapi_app/requirements.txt
 python fastapi_app/run.py
 ```
 
 Открыть:
 
 - UI: `http://localhost:8000/`
 - Health: `http://localhost:8000/health`
 - Swagger: `http://localhost:8000/docs`
 
 ---
 
 ## 🐳 Docker
 
 ```bash
 docker build -t pharmacy-app .
 docker run --rm -p 8000:8000 \
   -e BASE_URL=http://localhost:8000 \
   --name pharmacy pharmacy-app
 ```
 
 С сохранением данных:
 
 ```bash
 docker run --rm -p 8000:8000 \
   -e BASE_URL=http://localhost:8000 \
   -v ${PWD}/server/data:/app/server/data \
   -v ${PWD}/public/uploads:/app/public/uploads \
   --name pharmacy pharmacy-app
 ```
 
 ---
 
 ## ☁️ Railway
 
 В `railway.toml` настроены volumes:
 
 - `/app/server/data`
 - `/app/public/uploads`
 
 Минимум добавь в Variables:
 
 - `BASE_URL` = `https://<твой-домен-на-railway>`
 
 ---
 
 ## 🧭 Страницы
 
 - `/index.html`
 - `/catalog.html`
 - `/product.html?id=<productId>`
 - `/cart.html`
 - `/orders.html`
 - `/admin.html`
 
 ---
 
 ## 🔌 API (основное)
 
 - `POST /api/auth`
 - `POST /api/register`
 - `GET /api/me`
 - `GET /api/products`
 - `POST /api/orders`
 - `GET /api/orders`
 - `PUT /api/orders/{id}`
 - `POST /api/upload` (admin)
 
 ---
 
 ## 📄 Лицензия
 
 Учебный/дипломный проект.
