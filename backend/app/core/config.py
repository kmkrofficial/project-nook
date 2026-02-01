from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Project Nook"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "changethis" # TODO: Change in production
    DATABASE_URL: str = "sqlite+aiosqlite:///./nook.db"
    
    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
