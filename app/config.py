"""
Configuration module - Load settings from .env file.
Sprint 2: Chỉ giữ Basic Auth, bỏ source/dest config.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Web UI Basic Auth
    basic_auth_user: str = Field(
        default="admin",
        description="Username cho Basic Auth"
    )
    basic_auth_pass: str = Field(
        default="changeme",
        description="Password cho Basic Auth"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Singleton settings instance
settings = Settings()
