import os
import secrets
import uuid
from typing import Optional

from fastapi import HTTPException, Request

from .store import read_store, write_store
from .security import password_manager, credentials_vault

TOKENS: dict[str, str] = {}
EMAIL_TOKENS: dict[str, str] = {}


def _persist_session(token: str, user_id: str) -> None:
    store = read_store()
    sessions = store.get("sessions")
    if not isinstance(sessions, dict):
        sessions = {}
        store["sessions"] = sessions
    sessions[token] = user_id
    write_store(store)


def _lookup_session_user_id(token: str) -> Optional[str]:
    store = read_store()
    sessions = store.get("sessions")
    if not isinstance(sessions, dict):
        return None
    user_id = sessions.get(token)
    return user_id if isinstance(user_id, str) else None


def get_bearer_token(request: Request) -> Optional[str]:
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth:
        return None
    if not auth.lower().startswith("bearer "):
        return None
    token = auth.split(" ", 1)[1].strip()
    return token or None


def require_user(request: Request) -> dict:
    token = get_bearer_token(request)
    if not token:
        raise HTTPException(status_code=401, detail={"error": "Требуется вход"})

    store = read_store()
    user_id = TOKENS.get(token)
    if not user_id:
        user_id = _lookup_session_user_id(token)
        if user_id:
            TOKENS[token] = user_id
    user = next((u for u in store["users"] if u.get("id") == user_id), None)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "Сессия невалидна"})
    return user


def require_admin(request: Request) -> dict:
    user = require_user(request)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail={"error": "Требуется админ"})
    return user


def send_email_confirmation(email: str, token: str) -> None:
    base_url = os.getenv("BASE_URL") or ""
    confirm_url = f"{base_url}/confirm-email.html?token={token}" if base_url else f"/confirm-email.html?token={token}"
    print("=" * 60)
    print("EMAIL УВЕДОМЛЕНИЕ")
    print(f"Кому: {email}")
    print("Тема: Подтвердите ваш email")
    print(f"Ссылка: {confirm_url}")
    print("=" * 60)


def login(email: str, password: str) -> dict:
    store = read_store()
    user = next((u for u in store["users"] if u.get("email") == email), None)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "Неверные данные"})
    
    # Расшифровываем пароль пользователя для проверки
    decrypted_user = credentials_vault.decrypt_credentials(user)
    
    # Проверяем пароль
    if not password_manager.verify_password(password, decrypted_user.get("password", "")):
        raise HTTPException(status_code=401, detail={"error": "Неверные данные"})

    token = secrets.token_urlsafe(32)
    TOKENS[token] = user.get("id")
    _persist_session(token, user.get("id"))
    return {
        "token": token,
        "role": user.get("role"),
        "email": user.get("email"),
        "discountCard": bool(user.get("discountCard")),
    }


def register_user(email: str, password: str) -> dict:
    store = read_store()
    if not email or not password:
        raise HTTPException(status_code=400, detail={"error": "Email и пароль обязательны"})
    if any(u.get("email") == email for u in store["users"]):
        raise HTTPException(status_code=409, detail={"error": "Email уже зарегистрирован"})

    # Хешируем пароль
    hashed_password = password_manager.hash_password(password)

    new_user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "password": hashed_password,
        "role": "user",
        "discountCard": False,
        "emailVerified": False,
    }
    
    # Шифруем учетные данные перед сохранением
    encrypted_user = credentials_vault.encrypt_credentials(new_user)
    store["users"].append(encrypted_user)
    write_store(store)

    email_token = secrets.token_hex(32)
    EMAIL_TOKENS[email_token] = new_user["id"]
    send_email_confirmation(email, email_token)

    token = secrets.token_urlsafe(32)
    TOKENS[token] = new_user["id"]
    _persist_session(token, new_user["id"])
    return {
        "token": token,
        "role": new_user["role"],
        "email": new_user["email"],
        "discountCard": False,
        "emailVerified": False,
        "message": "На ваш email отправлено письмо для подтверждения",
    }


def confirm_email(token: str) -> dict:
    if not token or token not in EMAIL_TOKENS:
        raise HTTPException(status_code=400, detail={"error": "Неверный токен подтверждения"})

    user_id = EMAIL_TOKENS[token]
    store = read_store()
    user = next((u for u in store["users"] if u.get("id") == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail={"error": "Пользователь не найден"})

    user["emailVerified"] = True
    EMAIL_TOKENS.pop(token, None)
    write_store(store)
    return {"message": "Email успешно подтверждён"}
