import json
import os
import uuid
from pathlib import Path

from fastapi import HTTPException
from .security import password_manager, credentials_vault


def store_path() -> Path:
    env_path = os.getenv("STORE_PATH")
    if env_path:
        return Path(env_path)

    candidates = [
        Path("server") / "data" / "store.json",
        Path("data") / "store.json",
        Path("store.json"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


def read_store() -> dict:
    p = store_path()
    if not p.exists():
        raise HTTPException(status_code=500, detail={"error": f"Файл данных не найден: {p}"})

    try:
        raw = p.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("Файл данных пуст")
        store = json.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": f"Ошибка чтения данных: {e}"})

    if not isinstance(store.get("products"), list):
        raise HTTPException(status_code=500, detail={"error": "Неверная структура данных: отсутствует массив products"})
    if not isinstance(store.get("users"), list):
        raise HTTPException(status_code=500, detail={"error": "Неверная структура данных: отсутствует массив users"})
    if not isinstance(store.get("orders"), list):
        store["orders"] = []

    migrated = migrate_legacy_passwords(store)
    ensure_admin_user(store)
    if migrated:
        write_store(store)
    return store


def migrate_legacy_passwords(store: dict) -> bool:
    migrated_any = False
    users = store.get("users") or []
    for u in users:
        pwd = u.get("password")
        if not isinstance(pwd, str) or not pwd:
            continue
        # Новый формат: salt:hash
        if ":" in pwd and len(pwd.split(":", 1)[0]) >= 16:
            continue
        # Старый формат (plain) -> мигрируем
        u["password"] = password_manager.hash_password(pwd)
        migrated_any = True
    return migrated_any


def write_store(store: dict) -> None:
    p = store_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def ensure_admin_user(store: dict) -> None:
    admin_email = os.getenv("ADMIN_EMAIL")
    admin_password = os.getenv("ADMIN_PASSWORD")
    if not admin_email or not admin_password:
        return

    users = store.get("users", [])
    existing_admin = next((u for u in users if u.get("role") == "admin"), None)
    if existing_admin:
        if existing_admin.get("email") != admin_email:
            # Обновляем email админа
            decrypted_admin = credentials_vault.decrypt_credentials(existing_admin)
            decrypted_admin["email"] = admin_email
            encrypted_admin = credentials_vault.encrypt_credentials(decrypted_admin)
            
            # Заменяем старого админа на обновленного
            admin_index = next((i for i, u in enumerate(users) if u.get("role") == "admin"), None)
            if admin_index is not None:
                users[admin_index] = encrypted_admin
                store["users"] = users
                write_store(store)
        return

    # Создаем нового админа
    hashed_password = password_manager.hash_password(admin_password)
    new_admin = {
        "id": str(uuid.uuid4()),
        "email": admin_email,
        "password": hashed_password,
        "role": "admin",
        "discountCard": True,
        "emailVerified": True,
    }
    
    # Шифруем учетные данные админа
    encrypted_admin = credentials_vault.encrypt_credentials(new_admin)
    users.append(encrypted_admin)
    store["users"] = users
    write_store(store)


__all__ = [
    "store_path",
    "read_store",
    "write_store",
    "ensure_admin_user",
]
