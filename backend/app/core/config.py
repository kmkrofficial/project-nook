from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Optional
from pathlib import Path
import yaml
import os

def _load_yaml_config() -> dict:
    """Load configuration from config.yml if it exists."""
    config_path = Path(__file__).parent.parent.parent / "config.yml"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}

def _get_default_vault_path() -> str:
    """Get the default vault path, checking YAML config first."""
    yaml_config = _load_yaml_config()
    
    # Check YAML config
    storage_config = yaml_config.get("storage", {})
    vault_path = storage_config.get("vault_path")
    
    if vault_path:
        # Expand ~ to user home directory
        return str(Path(vault_path).expanduser())
    
    # Default to ~/.nook/vault
    return str(Path.home() / ".nook" / "vault")

class Settings(BaseSettings):
    PROJECT_NAME: str = "Project Nook"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "changethis" # TODO: Change in production
    DATABASE_URL: str = "sqlite+aiosqlite:///./nook.db"
    DOMAIN: str = "localhost"
    NOOK_WORKERS: int = 1
    NOOK_STORAGE_PATH: str = _get_default_vault_path()
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15  # Short-lived access tokens
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CSRF_SECRET: str = "csrf-secret-change-in-prod"
    
    @field_validator("SECRET_KEY")
    @classmethod
    def check_secret_key(cls, v: str) -> str:
        if v == "changethis":
            raise ValueError("SECRET_KEY must be set to a secure value in production.")
        return v

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
