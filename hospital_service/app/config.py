"""
Hospital Service Configuration
==============================

Configuration for the local hospital service.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    """
    Hospital service configuration.
    
    This service runs locally at each hospital and handles
    all sensitive medical imaging processing.
    """
    
    # Application
    APP_NAME: str = "QuantumFed Hospital Service"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    HOSPITAL_ID: str = Field(
        default="",
        description="Hospital ID assigned after registration"
    )
    HOSPITAL_NAME: str = Field(
        default="Development Hospital",
        description="Hospital name for display"
    )
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    
    # Federated Server Connection
    FEDERATED_SERVER_URL: str = "http://localhost:8000"
    FEDERATED_API_VERSION: str = "v1"
    
    # Authentication (tokens from federated server)
    ACCESS_TOKEN: str = Field(
        default="",
        description="JWT access token from federated server"
    )
    REFRESH_TOKEN: str = Field(
        default="",
        description="JWT refresh token from federated server"
    )
    
    # Local Storage
    UPLOAD_DIR: Path = Path("./uploads")
    MODEL_DIR: Path = Path("./models")
    TEMP_DIR: Path = Path("./temp")
    
    # MRI Processing
    MRI_TARGET_SIZE: tuple = (128, 128)  # Resize all MRI to this size
    MRI_CHANNELS: int = 1  # Grayscale
    
    # Autoencoder Configuration
    AUTOENCODER_LATENT_DIM: int = 32  # Latent dimension before PCA
    AUTOENCODER_EPOCHS: int = 50
    AUTOENCODER_BATCH_SIZE: int = 16
    
    # PCA Configuration
    PCA_OUTPUT_DIM: int = 8  # Final dimension after PCA
    PCA_MIN_EXPLAINED_VARIANCE: float = 0.8  # Minimum variance to retain
    
    # Security
    SECRET_KEY: str = "HOSPITAL_LOCAL_SECRET_CHANGE_IN_PRODUCTION"
    ALLOWED_EXTENSIONS: set = {".nii", ".nii.gz", ".dcm", ".png", ".jpg", ".jpeg"}
    MAX_UPLOAD_SIZE_MB: int = 100
    
    # Privacy Settings
    AUTO_DELETE_RAW_AFTER_PROCESSING: bool = True
    HASH_PATIENT_IDS: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
