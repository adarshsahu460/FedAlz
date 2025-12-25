"""
Federated Server Configuration
==============================

Central configuration for the federated server.
All sensitive values should be loaded from environment variables in production.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """
    Server configuration with security-first defaults.
    
    Environment variables override these values.
    Create a .env file for local development.
    """
    
    # Application
    APP_NAME: str = "QuantumFed Federated Server"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    # Using SQLite for development; use PostgreSQL in production
    DATABASE_URL: str = "sqlite+aiosqlite:///./quantumfed.db"
    
    # Security
    SECRET_KEY: str = Field(
        default="DEVELOPMENT_SECRET_KEY_CHANGE_IN_PRODUCTION_abc123xyz",
        description="JWT secret key - MUST be changed in production"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS - Restrict in production
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",   # React frontend (Vite)
        "http://127.0.0.1:3000",
        "http://localhost:8001",   # Hospital service
        "http://127.0.0.1:8001",
        "http://localhost:5173",   # Vite alternative port
        "http://127.0.0.1:5173",
    ]
    
    # Latent Vector Constraints
    # These are STRICT - any deviation indicates potential attack or misconfiguration
    LATENT_VECTOR_DIMENSION: int = 8  # Exactly 8 dimensions after PCA
    MAX_LATENT_VALUE: float = 100.0   # Sanity check for vector values
    
    # Rate Limiting
    MAX_SUBMISSIONS_PER_MINUTE: int = 60
    
    # Privacy Settings
    # CRITICAL: These settings enforce privacy guarantees
    ACCEPT_RAW_IMAGES: bool = False  # NEVER set to True
    LOG_LATENT_VECTORS: bool = False  # Avoid logging sensitive data
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Using lru_cache ensures we only load settings once.
    """
    return Settings()


# Export commonly used settings
settings = get_settings()
