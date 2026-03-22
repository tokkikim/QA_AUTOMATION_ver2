"""
VeriFlow Backend Configuration
환경 변수 및 애플리케이션 설정 관리
"""
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """애플리케이션 설정"""

    # Application
    APP_NAME: str = "VeriFlow"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./veriflow.db"

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Playwright
    PLAYWRIGHT_HEADLESS: bool = False
    PLAYWRIGHT_TIMEOUT: int = 30000  # milliseconds

    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30  # seconds

    # Storage
    RECORDINGS_DIR: str = "./recordings"
    SCREENSHOTS_DIR: str = "./screenshots"
    VIDEOS_DIR: str = "./videos"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )


# Global settings instance
settings = Settings()
