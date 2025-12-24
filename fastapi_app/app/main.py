from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path

from .routers.api import router as api_router
from .routers.health import router as health_router
from .routers.credentials import router as credentials_router

app = FastAPI(
    title="Зелёная Аптека API",
    description="API для онлайн-аптеки",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict):
        payload = exc.detail
    else:
        payload = {"error": exc.detail}
    return JSONResponse(status_code=exc.status_code, content=payload)

app.include_router(health_router)
app.include_router(api_router)
app.include_router(credentials_router, prefix="/api/v1", tags=["credentials"])

# Подключаем статику для загруженных изображений
uploads_path = os.getenv("UPLOADS_PATH", "public/uploads")
print(f"Uploads path: {uploads_path}")
if Path(uploads_path).exists():
    app.mount("/uploads", StaticFiles(directory=uploads_path), name="uploads")
    print("Uploads route mounted successfully")
else:
    print("Uploads directory does not exist")

# Подключаем фронтенд (визуал) из папки public
static_path = Path("public")
if static_path.exists():
    app.mount("/", StaticFiles(directory="public", html=True), name="public")

# Подключаем роутеры (раскомментируйте, когда они будут готовы)
# from .api.v1.endpoints import items, users, auth
# app.include_router(items.router, prefix="/api/v1/items", tags=["items"])
# app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
# app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
