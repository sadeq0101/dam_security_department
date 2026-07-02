import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # تنظیمات امنیتی و دیتابیس
    SECRET_KEY = os.getenv("SECRET_KEY", "your-fallback-secret-key")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "27017")
    DB_USERNAME = os.getenv("DB_USERNAME")
    DB_PASSWORD = os.getenv("DB_PASSWORD")

    # نام دیتابیس‌ها
    USER_DB_NAME = os.getenv("USER_DB_NAME", "dez_dam")
    MANAGER_DB_NAME = os.getenv("MANAGER_DB_NAME", "managing")

    @classmethod
    def get_mongo_uri(cls, host=None, port=None):
        host = host or cls.DB_HOST
        port = port or cls.DB_PORT

        if cls.DB_USERNAME and cls.DB_PASSWORD:
            return f"mongodb://{cls.DB_USERNAME}:{cls.DB_PASSWORD}@{host}:{port}/?authSource=admin"

        return f"mongodb://{host}:{port}/"

