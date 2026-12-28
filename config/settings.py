from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_ENV: str = "development"
    JWT_SECRET: str = "change-me-in-env"
    JWT_ALGORITHM: str = "HS256"
    WEBHOOK_HMAC_SECRET: str = "change-me-hmac-secret"

    DATABASE_URL: str = "postgresql+asyncpg://app_user:password@localhost:5432/enterprise_ai"
    ADMIN_DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/enterprise_ai"
    MONGO_URL: str = "mongodb://localhost:27017/enterprise_ai"
    GEMINI_API_KEY:str=""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()