"""
إعدادات المشروع العامة.
كل القيم تنقرا من ملف .env تلقائياً عبر pydantic-settings.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # Security / JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # App
    APP_NAME: str = "BAMS"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# نستخدم هذا المتغير بكل مكان بالمشروع بدل ما نقرا .env كل مرة
settings = Settings()
