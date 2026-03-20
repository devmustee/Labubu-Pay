from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Labubu Pay API"
    env: str = "development"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/labubu_pay"
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60

    # Redis: leave empty to skip (OTP falls back to in-process memory).
    redis_url: str = "redis://localhost:6379/0"
    otp_ttl_seconds: int = 300
    # Fixed OTP in development only (when env=development). Otherwise random 6-digit.
    dev_otp_fixed: str = "123456"

    # Webhook HMAC secrets (set in production). Empty => webhook endpoints reject signatures.
    paystack_webhook_secret: str = ""
    # Flutterwave dashboard "secret hash" for verif-hash header.
    flutterwave_webhook_secret_hash: str = ""
    # Local only: accept webhooks without signature verification (never enable in prod).
    webhooks_insecure_dev: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
