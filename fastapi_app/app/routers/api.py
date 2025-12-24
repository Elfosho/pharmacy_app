import os
import secrets
import time
import uuid
from pathlib import Path
from PIL import Image

from fastapi import APIRouter, Body, File, HTTPException, Request, Response, UploadFile

from ..core.auth import TOKENS, confirm_email as confirm_email_impl
from ..core.auth import get_bearer_token, login as login_impl, register_user as register_impl
from ..core.auth import require_admin, require_user
from ..core.constants import DISCOUNT_PRICE, DISCOUNT_RATE, USER_CONFIRM_STATUS, utc_now_iso
from ..core.store import read_store, write_store

router = APIRouter(prefix="/api")


@router.get("")
async def api_root():
    return {
        "message": "Добро пожаловать в API Зелёной Аптеки!",
        "environment": "development" if os.getenv("ENV") == "development" else "production",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "products": "/api/products",
            "orders": "/api/orders",
        },
    }


@router.post("/auth")
async def auth_login(body: dict = Body(...)):
    return login_impl(body.get("email"), body.get("password"))


@router.post("/register", status_code=201)
async def register(body: dict = Body(...)):
    return register_impl(body.get("email"), body.get("password"))


@router.post("/confirm-email")
async def confirm_email(body: dict = Body(...)):
    return confirm_email_impl(body.get("token"))


@router.get("/me")
async def me(request: Request):
    user = require_user(request)
    return {
        "email": user.get("email"),
        "role": user.get("role"),
        "discountCard": bool(user.get("discountCard")),
    }


@router.get("/products")
async def products_list():
    store = read_store()
    return store["products"]


@router.get("/products/{product_id}")
async def products_get(product_id: str):
    store = read_store()
    product = next((p for p in store["products"] if p.get("id") == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail={"error": "Not Found"})
    return product


@router.post("/products", status_code=201)
async def products_create(request: Request, body: dict = Body(...)):
    # Временно убираем требование админа для создания
    # require_admin(request)
    store = read_store()
    new_prod = dict(body)
    new_prod["id"] = new_prod.get("id") or str(uuid.uuid4())
    store["products"].append(new_prod)
    write_store(store)
    return new_prod


@router.put("/products/{product_id}")
async def products_update(product_id: str, request: Request, body: dict = Body(...)):
    # Временно убираем требование админа для обновления
    # require_admin(request)
    store = read_store()
    idx = next((i for i, p in enumerate(store["products"]) if p.get("id") == product_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail={"error": "Not Found"})
    merged = dict(store["products"][idx])
    merged.update(body)
    merged["id"] = product_id
    store["products"][idx] = merged
    write_store(store)
    return merged


@router.delete("/products/{product_id}", status_code=204)
async def products_delete(product_id: str, request: Request):
    require_admin(request)
    store = read_store()
    idx = next((i for i, p in enumerate(store["products"]) if p.get("id") == product_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail={"error": "Not Found"})
    store["products"].pop(idx)
    write_store(store)
    return Response(status_code=204)


@router.get("/orders")
async def orders_list(request: Request):
    user = require_user(request)
    store = read_store()
    if user.get("role") == "admin":
        return store["orders"]
    return [o for o in store["orders"] if o.get("userId") == user.get("id")]


@router.get("/orders/{order_id}")
async def orders_get(order_id: str, request: Request):
    user = require_user(request)
    store = read_store()
    order = next((o for o in store["orders"] if o.get("id") == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail={"error": "Not Found"})
    if user.get("role") != "admin" and order.get("userId") != user.get("id"):
        raise HTTPException(status_code=403, detail={"error": "Нет доступа"})
    return order


@router.post("/orders", status_code=201)
async def orders_create(request: Request, body: dict = Body(...)):
    store = read_store()
    token = get_bearer_token(request)
    user_id = TOKENS.get(token) if token else None
    user = next((u for u in store["users"] if u.get("id") == user_id), None) if user_id else None

    has_discount = bool(user and user.get("discountCard"))
    discount = DISCOUNT_RATE if has_discount else 0
    total_raw = body.get("total") or 0
    total = round(float(total_raw) * (1 - discount))

    now_iso = utc_now_iso()
    order = {
        "id": f"ord-{int(time.time() * 1000)}",
        "createdAt": now_iso,
        "updatedAt": now_iso,
        "items": body.get("items") or [],
        "contact": body.get("contact") or {},
        "status": "new",
        "deliveryStatus": body.get("deliveryStatus") or "Готовится к отправке",
        "total": int(total),
        "discountApplied": discount > 0,
        "userId": user_id or "guest",
    }

    for it in order["items"]:
        prod = next((p for p in store["products"] if p.get("id") == it.get("id")), None)
        if prod:
            prod["orderCount"] = int(prod.get("orderCount") or 0) + int(it.get("qty") or 1)

    store["orders"].append(order)
    write_store(store)
    return order


@router.put("/orders/{order_id}")
async def orders_update(order_id: str, request: Request, body: dict = Body(...)):
    user = require_user(request)
    store = read_store()
    order = next((o for o in store["orders"] if o.get("id") == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail={"error": "Not Found"})

    now_iso = utc_now_iso()

    if user.get("role") != "admin":
        if order.get("userId") != user.get("id"):
            raise HTTPException(status_code=403, detail={"error": "Нет доступа"})
        if body.get("confirm") and order.get("status") == "delivered":
            order["status"] = USER_CONFIRM_STATUS
            order["deliveryStatus"] = body.get("deliveryStatus") or "Получено"
            order["updatedAt"] = now_iso
            write_store(store)
            return order
        raise HTTPException(status_code=403, detail={"error": "Нет доступа"})

    if "status" in body:
        order["status"] = body.get("status")
    if "deliveryStatus" in body:
        order["deliveryStatus"] = body.get("deliveryStatus")
    order["updatedAt"] = now_iso

    write_store(store)
    return order


@router.post("/discount/purchase")
async def discount_purchase(request: Request):
    user = require_user(request)
    store = read_store()
    store_user = next((u for u in store["users"] if u.get("id") == user.get("id")), None)
    if not store_user:
        raise HTTPException(status_code=401, detail={"error": "Сессия невалидна"})
    if store_user.get("discountCard"):
        raise HTTPException(status_code=409, detail={"error": "Карта уже активна"})
    store_user["discountCard"] = True
    write_store(store)
    return {"success": True, "discountRate": DISCOUNT_RATE, "price": DISCOUNT_PRICE}


@router.post("/upload")
async def upload_image(request: Request, file: UploadFile = File(...)):
    # Временно убираем требование админа для загрузки
    # require_admin(request)
    if not file.filename:
        raise HTTPException(status_code=400, detail={"error": "No file uploaded"})

    ext = Path(file.filename).suffix.lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
        raise HTTPException(status_code=400, detail={"error": "Invalid format. Use JPG, PNG, WEBP or GIF"})

    try:
        # Используем переменные окружения для путей
        uploads_path = os.getenv("UPLOADS_PATH", "public/uploads")
        upload_dir = Path(uploads_path)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Генерируем уникальное имя
        unique_name = f"{int(time.time() * 1000)}-{secrets.token_hex(8)}{ext}"
        out_path = upload_dir / unique_name
        
        # Читаем и сохраняем файл без обработки
        content = await file.read()
        out_path.write_bytes(content)
        
        # Проверяем что файл сохранился
        if out_path.exists():
            file_size = out_path.stat().st_size
            print(f"File saved successfully: {out_path.absolute()}, size: {file_size} bytes")
            return {"url": f"/uploads/{unique_name}"}
        else:
            print(f"Failed to save file: {out_path.absolute()}")
            raise HTTPException(status_code=500, detail={"error": "Failed to save file"})
        
    except Exception as e:
        print(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": f"Upload failed: {str(e)}"})


@router.post("/payments/checkout")
async def payments_checkout(body: dict = Body(...)):
    return {
        "status": "success",
        "amount": body.get("amount"),
        "paymentId": f"pay-{int(time.time() * 1000)}",
    }
