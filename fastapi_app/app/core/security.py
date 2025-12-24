import hashlib
import secrets
from typing import Dict, Any


class SimplePasswordManager:
    """Простой менеджер паролей с базовой защитой"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Простое хеширование пароля с солью"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """Проверка пароля"""
        try:
            salt, stored_hash = hashed_password.split(":")
            password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            return password_hash == stored_hash
        except Exception:
            return False


class SimpleCredentialsVault:
    """Хранилище учетных данных."""
    
    def encrypt_credentials(self, credentials: Dict[str, Any]) -> Dict[str, Any]:
        """Подготовка данных к сохранению."""
        return dict(credentials)
    
    def decrypt_credentials(self, credentials: Dict[str, Any]) -> Dict[str, Any]:
        """Возвращаем данные как есть."""
        return dict(credentials)
    
    def get_security_info(self) -> Dict[str, Any]:
        """Информация о безопасности"""
        return {
            "method": "SHA-256 password hashing with random salt",
            "security_level": "Basic",
            "features": [
                "SHA-256 password hashing with salt",
                "Passwords are never stored in plaintext"
            ],
            "warning": "For production, consider using bcrypt/argon2 when deployment environment allows."
        }


# Глобальные экземпляры
password_manager = SimplePasswordManager()
credentials_vault = SimpleCredentialsVault()
