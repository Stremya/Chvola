import os
from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_NAME = BASE_DIR / "salon.db"

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Токен не найден! Проверьте файл .env и попробуйте снова.")

ADMIN = os.getenv("ADMIN_ID")
if not ADMIN:
    raise RuntimeError("ID администратора не найден! Убедитесь в корректности и попробуйте снова")

try:
    admin_id = int(ADMIN)
except ValueError:
    raise RuntimeError(
        f"Критическая ошибка в конфигурации! Значение ADMIN_ID в файле .env"
        f" должно быть чистым числом. Вы ввели '{ADMIN}'"
    )