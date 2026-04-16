"""
Application configuration with security hardening.

Security features:
- DEBUG mode cannot be True in production
- Sensitive defaults
- Secret validation
"""
from typing import Optional
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_core import PydanticCustomError
from dotenv import load_dotenv
import os

load_dotenv()


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Security measures:
    - DEBUG cannot be True in production
    - JWT secret minimum length enforced
    - API keys validated
    """

    # API Keys
    GOOGLE_API_KEY: str = Field(..., description="Google Gemini API key")
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key for Whisper")

    # Database
    DATABASE_URL: str = Field(..., description="PostgreSQL connection string")
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0", description="Redis connection string"
    )

    # Storage (S3/MinIO)
    S3_ENDPOINT: str = Field(default="", description="S3/MinIO endpoint URL")
    S3_ACCESS_KEY: str = Field(default="", description="S3/MinIO access key")
    S3_SECRET_KEY: str = Field(default="", description="S3/MinIO secret key")
    S3_BUCKET: str = Field(
        default="neuravault-files", description="S3/MinIO bucket name"
    )

    # Auth - Security critical
    JWT_SECRET: str = Field(..., description="JWT signing secret")
    JWT_EXPIRY_HOURS: int = Field(default=24, ge=1, le=720, description="JWT token expiry in hours")
    ALGORITHM: str = "HS256"

    # App Settings
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    ENVIRONMENT: str = Field(default="production", description="Environment name")
    API_V1_PREFIX: str = "/api/v1"

    # Embedding Settings
    EMBEDDING_MODEL: str = "models/gemini-embedding-2-preview"
    EMBEDDING_DIMENSION: int = 768
    CHUNK_SIZE_TOKENS: int = 512
    CHUNK_OVERLAP_TOKENS: int = 50

    # Celery Settings
    CELERY_BROKER_URL: str = Field(default="", description="Celery broker URL")

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=60, ge=1, le=10000)

# Trust X-Forwarded-For from these IPs only — prevents spoofing.
# Docker bridge network (172.16.0.0/12) included so rate limiting works
# behind Caddy — without it all proxied requests hit the same counter.
TRUSTED_PROXIES: set = {"127.0.0.1", "localhost", "172.16.0.0/12"}

    # Stripe
    STRIPE_SECRET_KEY: str = Field(default="", description="Stripe secret key")
    STRIPE_PRO_PRICE_ID: str = Field(default="", description="Stripe Pro plan price ID")
    STRIPE_TEAM_PRICE_ID: str = Field(default="", description="Stripe Team plan price ID")
    STRIPE_WEBHOOK_SECRET: str = Field(
        default="", description="Stripe webhook signing secret"
    )

    # Search Settings
    DEFAULT_TOP_K: int = Field(default=10, ge=1, le=100)
    MIN_SIMILARITY_THRESHOLD: float = Field(default=0.7, ge=0.0, le=1.0)

    # Google OAuth (Gmail integration)
    GOOGLE_CLIENT_ID: str = Field(default="", description="Google OAuth client ID")
    GOOGLE_CLIENT_SECRET: str = Field(
        default="", description="Google OAuth client secret"
    )
    GOOGLE_REDIRECT_URI: str = Field(
        default="http://localhost:8000/api/v1/gmail/callback",
        description="OAuth redirect URI",
    )

    # Email (for digests)
    SMTP_HOST: str = Field(default="", description="SMTP host")
    SMTP_PORT: int = Field(default=587, ge=1, le=65535, description="SMTP port")
    SMTP_USER: str = Field(default="", description="SMTP username")
    SMTP_PASS: str = Field(default="", description="SMTP password")
    SMTP_FROM: str = Field(default="noreply@neuravault.app", description="From email")

    model_config = SettingsConfigDict(
        env_file=".env", 
        case_sensitive=True, 
        extra="ignore"
    )

    @field_validator("DEBUG")
    @classmethod
    def validate_debug_mode(cls, v: bool) -> bool:
        """
        SECURITY: No-op validator — the authoritative DEBUG/ENVIRONMENT
        cross-field check is in validate_production_settings below.
        This avoids Pydantic field-order dependency bugs.
        """
        return v


    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """
        Ensure JWT secret is sufficiently long for security.
        Minimum 32 characters recommended for HS256.
        """
        if len(v) < 32:
            raise ValueError(
                "JWT_SECRET must be at least 32 characters long for security. "
                "Generate a secure random string."
            )
        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Normalize and validate environment name."""
        return v.lower().strip()


    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """
        SECURITY: Runs after all fields are populated.
        Enforces DEBUG=False for all non-local environments.
        """
        # SECURITY: Block DEBUG=True in any non-local environment
        if self.DEBUG and self.ENVIRONMENT not in ("local", "development"):
            raise ValueError(
                f"DEBUG=True is not allowed when ENVIRONMENT={self.ENVIRONMENT!r}. "
                "Set ENVIRONMENT=local or ENVIRONMENT=development."
            )

        # SECURITY: Warn about OAuth redirect URI in production
        if self.ENVIRONMENT == "production" and "localhost" in self.GOOGLE_REDIRECT_URI:
            import warnings
            warnings.warn(
                "GOOGLE_REDIRECT_URI contains localhost — "
                "this will not work in production"
            )

        return self



# Global settings instance
settings = Settings()
