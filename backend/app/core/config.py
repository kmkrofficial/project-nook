from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Project Nook"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "changethis" # TODO: Change in production
    DATABASE_URL: str = "sqlite+aiosqlite:///./nook.db"
    DOMAIN: str = "localhost"
    NOOK_WORKERS: int = 1
    NOOK_STORAGE_PATH: str = "./vault"
    NOOK_STORAGE_PATH: str = "./vault"
    
    @field_validator("SECRET_KEY")
    @classmethod
    def check_secret_key(cls, v: str) -> str:
        if v == "changethis":
            raise ValueError("SECRET_KEY must be set to a secure value in production.")
        return v

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
