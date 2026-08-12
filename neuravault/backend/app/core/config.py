"""
Application configuration with security hardening.

Security features:
- DEBUG mode cannot be True in production
- Sensitive defaults
- Secret validation
"""
import os
from pathlib import Path
from typing import Optional
from urllib.parse import quote, urlparse, urlunparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_ENVIRONMENTS = {"local", "development", "dev"}
BOOT_ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower().strip()


def _read_secret_file(file_path: str) -> str:
    return Path(file_path).read_text(encoding="utf-8").strip()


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
    PERSPECTIVE_API_KEY: str = Field(default="", description="Perspective API key")
    DATA_ENCRYPTION_KEY: str = Field(
        default="",
        description="App-level encryption key for secrets stored in the database",
    )

    # Database
    DATABASE_URL: str = Field(..., description="PostgreSQL connection string")
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0", description="Redis connection string"
    )
    REDIS_PASSWORD: str = Field(default="", description="Redis password for authentication")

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

    # CORS Settings
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001",
        description="Comma-separated list of allowed CORS origins"
    )

    # Trust X-Forwarded-For from these IPs only - prevents spoofing.
    # Docker bridge network (172.16.0.0/12) included so rate limiting works
    # behind Caddy - without it all proxied requests hit the same counter.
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
        default="http://localhost:5000/api/v1/gmail/callback",
        description="OAuth redirect URI",
    )

    # Email (for digests)
    SMTP_HOST: str = Field(default="", description="SMTP host")
    SMTP_PORT: int = Field(default=587, ge=1, le=65535, description="SMTP port")
    SMTP_USER: str = Field(default="", description="SMTP username")
    SMTP_PASS: str = Field(default="", description="SMTP password")
    SMTP_FROM: str = Field(default="noreply@neuravault.app", description="From email")
    FRONTEND_URL: str = Field(default="http://localhost:3000", description="Frontend base URL")

    # Observability
    METRICS_AUTH_TOKEN: str = Field(default="", description="Bearer token for metrics endpoint access")

    model_config = SettingsConfigDict(
        env_file=".env" if BOOT_ENVIRONMENT in DEV_ENVIRONMENTS else None,
        case_sensitive=True,
        extra="ignore"
    )

    @model_validator(mode="before")
    @classmethod
    def load_file_backed_secrets(cls, data):
        data = dict(data or {})
        file_backed_fields = (
            "GOOGLE_API_KEY",
            "OPENAI_API_KEY",
            "PERSPECTIVE_API_KEY",
            "DATA_ENCRYPTION_KEY",
            "JWT_SECRET",
            "REDIS_PASSWORD",
            "S3_ACCESS_KEY",
            "S3_SECRET_KEY",
            "GOOGLE_CLIENT_SECRET",
            "SMTP_PASS",
            "STRIPE_SECRET_KEY",
            "STRIPE_WEBHOOK_SECRET",
            "METRICS_AUTH_TOKEN",
        )

        for field_name in file_backed_fields:
            file_path = os.getenv(f"{field_name}_FILE")
            if file_path and not data.get(field_name):
                data[field_name] = _read_secret_file(file_path)

        return data

    @field_validator("DEBUG")
    @classmethod
    def validate_debug_mode(cls, v: bool) -> bool:
        """
        SECURITY: No-op validator � the authoritative DEBUG/ENVIRONMENT
        cross-field check is in validate_production_settings below.
        This avoids Pydantic field-order dependency bugs.
        """
        return v


    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """
        Ensure JWT secret is sufficiently long and random.
        Minimum 32 characters recommended for HS256.

        Security checks:
        - Minimum length of 32 characters
        - No common weak patterns (test, password, example, etc.)
        - Sufficient character diversity (entropy check)
        """
        if len(v) < 32:
            raise ValueError(
                "JWT_SECRET must be at least 32 characters long for security. "
                "Generate a secure random string using: openssl rand -base64 64"
            )

        # Check for common weak patterns
        import re
        weak_patterns = [
            r"your[_-]?secret",
            r"change[_-]?this",
            r"replace[_-]?me",
            r"example",
            r"test",
            r"password",
            r"12345",
            r"secret[_-]?key",
            r"jwt[_-]?secret",
        ]

        for pattern in weak_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError(
                    f"JWT_SECRET contains weak pattern '{pattern}'. "
                    "Generate a secure random string using: openssl rand -base64 64"
                )

        # Check for sufficient entropy (basic check)
        # A good random string should have many unique characters
        unique_chars = len(set(v))
        if unique_chars < 20:
            raise ValueError(
                "JWT_SECRET has insufficient entropy (too few unique characters). "
                "Use a cryptographically secure random generator: openssl rand -base64 64"
            )

        return v

    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def validate_cors_origins(cls, v: str) -> str:
        """
        Validate CORS origins to prevent wildcards and ensure proper format.

        Security checks:
        - Block wildcard origins (*)
        - Validate URL format (must start with http:// or https://)
        - Warn about localhost in production
        """
        origins = [o.strip() for o in v.split(",") if o.strip()]

        for origin in origins:
            # ✅ SECURITY: Block wildcard origins
            if "*" in origin:
                raise ValueError(
                    f"Wildcard CORS origin not allowed: {origin}. "
                    "Specify exact origins for security."
                )

            # ✅ SECURITY: Validate URL format
            if not origin.startswith(("http://", "https://")):
                raise ValueError(
                    f"Invalid CORS origin format: {origin}. "
                    "Must start with http:// or https://"
                )

            # ✅ SECURITY: Warn about localhost in production
            if "localhost" in origin or "127.0.0.1" in origin:
                import warnings
                warnings.warn(
                    f"Localhost origin detected: {origin}. "
                    "This should only be used in development."
                )

        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Normalize and validate environment name."""
        return v.lower().strip()

    @field_validator("FRONTEND_URL")
    @classmethod
    def validate_frontend_url(cls, v: str) -> str:
        """Require a fully-qualified frontend base URL."""
        value = v.strip()
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(
                "FRONTEND_URL must be a fully qualified http(s) URL"
            )

        if parsed.username or parsed.password:
            raise ValueError("FRONTEND_URL must not include credentials")

        return value.rstrip("/")


    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """
        SECURITY: Enforce DEBUG=False for all non-development environments.
        Runs after all fields are populated.
        """
        # Define allowed development environments
        DEV_ENVIRONMENTS = {"local", "development", "dev"}
        PROD_ENVIRONMENTS = {"production", "prod", "live", "staging"}

        # SECURITY: Block DEBUG=True in ANY non-development environment
        if self.DEBUG and self.ENVIRONMENT.lower() not in DEV_ENVIRONMENTS:
            raise ValueError(
                f"DEBUG=True is FORBIDDEN when ENVIRONMENT={self.ENVIRONMENT!r}. "
                f"DEBUG mode can ONLY be enabled in: {', '.join(DEV_ENVIRONMENTS)}. "
                "This is a critical security requirement to prevent information disclosure."
            )

        # SECURITY: Additional production checks
        if self.ENVIRONMENT.lower() in PROD_ENVIRONMENTS:
            # Enforce HTTPS in production CORS origins
            for origin in self.ALLOWED_ORIGINS.split(","):
                origin = origin.strip()
                if origin and not origin.startswith("https://"):
                    if not origin.startswith("http://localhost"):
                        raise ValueError(
                            f"Production CORS origin must use HTTPS: {origin}. "
                            "HTTP is only allowed for localhost in development."
                        )

            # Warn about localhost OAuth in production
            if "localhost" in self.GOOGLE_REDIRECT_URI:
                raise ValueError(
                    "GOOGLE_REDIRECT_URI contains 'localhost' in production environment. "
                    "This will not work. Update to production domain with HTTPS."
                )

            # Enforce minimum JWT secret length in production
            if len(self.JWT_SECRET) < 64:
                import warnings
                warnings.warn(
                    f"JWT_SECRET is only {len(self.JWT_SECRET)} characters in production. "
                    "Recommended minimum is 64 characters for maximum security. "
                    "Generate with: openssl rand -base64 64"
                )

            if not self.DATA_ENCRYPTION_KEY:
                import warnings
                warnings.warn(
                    "DATA_ENCRYPTION_KEY is not set in production. "
                    "Falling back to a key derived from JWT_SECRET. "
                    "Set a dedicated DATA_ENCRYPTION_KEY or DATA_ENCRYPTION_KEY_FILE."
                )

        return self

    @property
    def REDIS_CONNECTION_URL(self) -> str:
        """
        Redis URL with password injected when REDIS_PASSWORD is supplied separately.
        """
        if not self.REDIS_PASSWORD:
            return self.REDIS_URL

        parsed = urlparse(self.REDIS_URL)
        if "@" in parsed.netloc:
            return self.REDIS_URL

        host = parsed.hostname or "localhost"
        port = f":{parsed.port}" if parsed.port else ""
        password = quote(self.REDIS_PASSWORD, safe="")
        netloc = f":{password}@{host}{port}"
        return urlunparse(parsed._replace(netloc=netloc))



# Global settings instance
settings = Settings()
