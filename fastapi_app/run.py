import os
import sys
import uvicorn
import shutil
from pathlib import Path

if __name__ == "__main__":
    # Добавляем текущую директорию в Python path
    sys.path.insert(0, '/app')

    data_store = Path("/app/server/data/store.json")
    seed_store = Path("/app/server/seed/store.json")
    try:
        if not data_store.exists() and seed_store.exists():
            data_store.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(seed_store, data_store)
            print(f"Seeded store.json into volume: {data_store}")
    except Exception as e:
        print(f"Warning: failed to seed store.json: {e}")
    
    # Получаем порт из переменных окружения или используем 8000 по умолчанию
    port = int(os.getenv("PORT", 8000))
    env = os.getenv("ENV", "production").lower()
    reload_enabled = env == "development"
    
    print(f"Starting server on port {port} with env={env}")
    print(f"Python path: {sys.path}")
    print(f"Current directory: {os.getcwd()}")
    
    try:
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=port,
            reload=reload_enabled,
            workers=1,
            log_level="info"
        )
    except Exception as e:
        print(f"Error starting server: {e}")
        sys.exit(1)
