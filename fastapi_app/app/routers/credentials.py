from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import uuid

from ..core.auth import require_admin, require_user
from ..core.store import read_store, write_store
from ..core.security import password_manager, credentials_vault

router = APIRouter()


class CredentialCreate(BaseModel):
    email: EmailStr
    password: str
    role: Optional[str] = "user"
    description: Optional[str] = None


class CredentialUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[str] = None
    description: Optional[str] = None


class CredentialResponse(BaseModel):
    id: str
    email: str
    role: str
    description: Optional[str] = None
    emailVerified: bool
    discountCard: bool
    createdAt: Optional[str] = None


@router.get("/credentials", response_model=List[CredentialResponse])
async def get_all_credentials(request: Request):
    """Получить все учетные данные (только для админа)"""
    admin = require_admin(request)
    store = read_store()
    
    credentials = []
    for user in store.get("users", []):
        # Расшифровываем данные для отображения
        decrypted_user = credentials_vault.decrypt_credentials(user)
        credentials.append({
            "id": user.get("id"),
            "email": decrypted_user.get("email"),
            "role": user.get("role"),
            "description": user.get("description"),
            "emailVerified": user.get("emailVerified", False),
            "discountCard": user.get("discountCard", False),
            "createdAt": user.get("createdAt")
        })
    
    return credentials


@router.get("/credentials/{user_id}", response_model=CredentialResponse)
async def get_credential(user_id: str, request: Request):
    """Получить учетные данные по ID"""
    user = require_user(request)
    
    # Пользователь может видеть только свои данные, админ - любые
    if user.get("role") != "admin" and user.get("id") != user_id:
        raise HTTPException(status_code=403, detail={"error": "Доступ запрещен"})
    
    store = read_store()
    target_user = next((u for u in store.get("users", []) if u.get("id") == user_id), None)
    
    if not target_user:
        raise HTTPException(status_code=404, detail={"error": "Пользователь не найден"})
    
    decrypted_user = credentials_vault.decrypt_credentials(target_user)
    return {
        "id": target_user.get("id"),
        "email": decrypted_user.get("email"),
        "role": target_user.get("role"),
        "description": target_user.get("description"),
        "emailVerified": target_user.get("emailVerified", False),
        "discountCard": target_user.get("discountCard", False),
        "createdAt": target_user.get("createdAt")
    }


@router.post("/credentials", response_model=CredentialResponse)
async def create_credential(credential: CredentialCreate, request: Request):
    """Создать новые учетные данные (только для админа)"""
    require_admin(request)
    
    store = read_store()
    
    # Проверяем, не существует ли уже пользователь с таким email
    if any(u.get("email") == credential.email for u in store.get("users", [])):
        raise HTTPException(status_code=409, detail={"error": "Email уже зарегистрирован"})
    
    # Хешируем пароль
    hashed_password = password_manager.hash_password(credential.password)
    
    new_user = {
        "id": str(uuid.uuid4()),
        "email": credential.email,
        "password": hashed_password,
        "role": credential.role,
        "description": credential.description,
        "discountCard": False,
        "emailVerified": False,
        "createdAt": str(uuid.uuid4())[:8]  # Простой timestamp
    }
    
    # Шифруем учетные данные перед сохранением
    encrypted_user = credentials_vault.encrypt_credentials(new_user)
    store["users"].append(encrypted_user)
    write_store(store)
    
    return {
        "id": new_user["id"],
        "email": new_user["email"],
        "role": new_user["role"],
        "description": new_user["description"],
        "emailVerified": new_user["emailVerified"],
        "discountCard": new_user["discountCard"],
        "createdAt": new_user["createdAt"]
    }


@router.put("/credentials/{user_id}", response_model=CredentialResponse)
async def update_credential(user_id: str, credential: CredentialUpdate, request: Request):
    """Обновить учетные данные"""
    user = require_user(request)
    
    # Пользователь может обновлять только свои данные, админ - любые
    if user.get("role") != "admin" and user.get("id") != user_id:
        raise HTTPException(status_code=403, detail={"error": "Доступ запрещен"})
    
    store = read_store()
    target_user = next((u for u in store.get("users", []) if u.get("id") == user_id), None)
    
    if not target_user:
        raise HTTPException(status_code=404, detail={"error": "Пользователь не найден"})
    
    # Расшифровываем текущие данные
    decrypted_user = credentials_vault.decrypt_credentials(target_user)
    
    # Обновляем данные
    if credential.email and credential.email != decrypted_user["email"]:
        # Проверяем, не занят ли новый email
        if any(u.get("email") == credential.email and u.get("id") != user_id for u in store.get("users", [])):
            raise HTTPException(status_code=409, detail={"error": "Email уже зарегистрирован"})
        decrypted_user["email"] = credential.email
    
    if credential.password:
        # Хешируем новый пароль
        decrypted_user["password"] = password_manager.hash_password(credential.password)
    
    if credential.role is not None and user.get("role") == "admin":
        target_user["role"] = credential.role
    
    if credential.description is not None and user.get("role") == "admin":
        target_user["description"] = credential.description
    
    # Шифруем обновленные данные
    encrypted_user = credentials_vault.encrypt_credentials(decrypted_user)
    
    # Обновляем в хранилище
    user_index = next((i for i, u in enumerate(store["users"]) if u.get("id") == user_id), None)
    if user_index is not None:
        # Сохраняем поля, которые не шифруются
        encrypted_user.update({
            "role": target_user.get("role"),
            "description": target_user.get("description"),
            "emailVerified": target_user.get("emailVerified", False),
            "discountCard": target_user.get("discountCard", False),
            "createdAt": target_user.get("createdAt")
        })
        store["users"][user_index] = encrypted_user
        write_store(store)
    
    return {
        "id": user_id,
        "email": decrypted_user["email"],
        "role": target_user.get("role"),
        "description": target_user.get("description"),
        "emailVerified": target_user.get("emailVerified", False),
        "discountCard": target_user.get("discountCard", False),
        "createdAt": target_user.get("createdAt")
    }


@router.delete("/credentials/{user_id}")
async def delete_credential(user_id: str, request: Request):
    """Удалить учетные данные (только для админа)"""
    require_admin(request)
    
    store = read_store()
    users = store.get("users", [])
    
    # Находим пользователя для удаления
    user_to_delete = next((u for u in users if u.get("id") == user_id), None)
    if not user_to_delete:
        raise HTTPException(status_code=404, detail={"error": "Пользователь не найден"})
    
    # Нельзя удалить админа
    decrypted_user = credentials_vault.decrypt_credentials(user_to_delete)
    if user_to_delete.get("role") == "admin":
        raise HTTPException(status_code=403, detail={"error": "Нельзя удалить администратора"})
    
    # Удаляем пользователя
    store["users"] = [u for u in users if u.get("id") != user_id]
    write_store(store)
    
    return {"message": "Пользователь успешно удален"}


@router.get("/credentials/security/info")
async def get_security_info(request: Request):
    """Получить информацию о безопасности системы (только для админа)"""
    require_admin(request)
    
    vault_info = credentials_vault.get_security_info()
    
    store = read_store()
    total_users = len(store.get("users", []))
    hashed_users = 0
    for u in store.get("users", []):
        pwd = u.get("password")
        if not isinstance(pwd, str):
            continue
        if ":" in pwd and len(pwd.split(":", 1)[0]) >= 16:
            hashed_users += 1
    
    return {
        "vault": vault_info,
        "statistics": {
            "total_users": total_users,
            "hashed_passwords": hashed_users,
            "hashing_coverage": f"{(hashed_users / total_users * 100):.1f}%" if total_users > 0 else "0%"
        },
        "security_features": [
            "SHA-256 password hashing with salt",
            "Passwords are stored only as salted hashes",
            "Auto-migration of legacy plaintext passwords"
        ]
    }
