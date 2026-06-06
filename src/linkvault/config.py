"""Application settings, overridable via env vars (prefix ``LINKVAULT_``)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LINKVAULT_", env_file=".env", extra="ignore"
    )

    database_url: str = "sqlite:///./linkvault.db"

    # Auth
    jwt_secret: str = "dev-only-secret-change-me-in-production-please"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 60

    # Plan limits
    free_tier_bookmark_limit: int = 20

    # Stripe (test mode). Empty by default so the app runs without billing.
    stripe_api_key: str = ""
    stripe_price_id: str = ""
    stripe_webhook_secret: str = ""
    checkout_success_url: str = "https://example.com/billing/success"
    checkout_cancel_url: str = "https://example.com/billing/cancel"


settings = Settings()
