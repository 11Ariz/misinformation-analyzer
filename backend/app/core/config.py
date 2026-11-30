import os
from pydantic_settings import BaseSettings
from typing import List


def _default_db_url() -> str:
    if os.getenv("VERCEL"):
        return "sqlite:////tmp/misinfo.db"
    return "sqlite:///./misinfo_dev.db"


class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_NAME: str = "MisInfo Analyzer"
    SECRET_KEY: str = "dev-secret-key-change-in-production"

    DATABASE_URL: str = _default_db_url()
    REDIS_URL: str = "redis://localhost:6379/0"

    JWT_SECRET_KEY: str = "dev-jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    EMAILS_FROM_EMAIL: str = "noreply@misinfo.local"

    FRONTEND_ORIGIN: str = "http://localhost:5173"
    ENCRYPTION_KEY: str = "dev-encryption-key"
    MFA_ISSUER_NAME: str = "MisInfo Analyzer"

    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_UPLOAD_EXTENSIONS: List[str] = [".pdf", ".txt", ".csv", ".docx"]

    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
