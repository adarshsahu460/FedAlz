"""
Pydantic Schemas for API Validation
===================================

Request and response models for the federated server API.
These schemas enforce strict validation to ensure data integrity.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, field_validator
import re

from ..config import settings


# =============================================================================
# Authentication Schemas
# =============================================================================

class HospitalRegistration(BaseModel):
    """Schema for hospital registration request."""
    
    name: str = Field(
        ..., 
        min_length=2, 
        max_length=255,
        description="Official name of the hospital",
        alias="hospital_name"
    )
    email: EmailStr = Field(
        ..., 
        description="Hospital administrator email"
    )
    password: str = Field(
        ..., 
        min_length=8,
        description="Secure password (min 8 characters)"
    )
    location: Optional[str] = Field(
        None,
        max_length=255,
        description="Hospital location (city, country)"
    )
    
    model_config = {"populate_by_name": True}


class HospitalLogin(BaseModel):
    """Schema for hospital login request."""
    
    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT token response."""
    
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(
        default=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        description="Token expiration time in seconds"
    )


class TokenRefresh(BaseModel):
    """Token refresh request."""
    
    refresh_token: str


class HospitalProfile(BaseModel):
    """Hospital profile response (public information)."""
    
    id: str
    name: str
    email: str
    location: Optional[str]
    is_verified: bool
    created_at: datetime
    total_submissions: int
    
    class Config:
        from_attributes = True


# =============================================================================
# Latent Vector Schemas
# =============================================================================

class LatentVectorSubmission(BaseModel):
    """
    Schema for submitting a privacy-preserving latent vector.
    
    CRITICAL PRIVACY NOTES:
    ----------------------
    - latent_vector MUST be exactly 8 dimensions (after PCA)
    - patient_id is a ONE-WAY HASH generated at the hospital
    - NO raw MRI data or patient-identifiable information is transmitted
    """
    
    patient_id: str = Field(
        ...,
        min_length=16,
        max_length=64,
        description="SHA-256 hash of patient identifier (generated locally)"
    )
    latent_vector: List[float] = Field(
        ...,
        min_length=8,
        max_length=8,
        description="8-dimensional PCA-reduced latent vector"
    )
    label: str = Field(
        ...,
        pattern=r'^(CN|EMCI)$',
        description="Classification label: CN (Cognitively Normal) or EMCI"
    )
    metadata: Optional[dict] = Field(
        default=None,
        description="Non-sensitive metadata (scan modality, etc.)"
    )
    autoencoder_version: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Version of autoencoder used for feature extraction"
    )
    pca_explained_variance: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Explained variance ratio of PCA (0-1)"
    )
    
    @field_validator('latent_vector')
    @classmethod
    def validate_latent_vector(cls, v: List[float]) -> List[float]:
        """
        Validate the latent vector dimensions and values.
        
        This is a CRITICAL security check:
        - Exactly 8 dimensions (PCA output)
        - Values within reasonable bounds (sanity check)
        """
        if len(v) != settings.LATENT_VECTOR_DIMENSION:
            raise ValueError(
                f'Latent vector must have exactly {settings.LATENT_VECTOR_DIMENSION} dimensions, '
                f'got {len(v)}'
            )
        
        for i, val in enumerate(v):
            if abs(val) > settings.MAX_LATENT_VALUE:
                raise ValueError(
                    f'Latent vector value at index {i} exceeds maximum allowed: '
                    f'{val} > {settings.MAX_LATENT_VALUE}'
                )
        
        return v
    
    @field_validator('patient_id')
    @classmethod
    def validate_patient_hash(cls, v: str) -> str:
        """Ensure patient_id looks like a proper hash."""
        if not re.match(r'^[a-fA-F0-9]+$', v):
            raise ValueError('patient_id must be a hexadecimal hash')
        return v.lower()


class LatentVectorResponse(BaseModel):
    """Response after successful latent vector submission."""
    
    id: str
    hospital_id: str
    patient_hash: str
    label: str
    submission_date: datetime
    message: str = "Latent vector successfully stored"
    
    class Config:
        from_attributes = True


class LatentVectorBatchSubmission(BaseModel):
    """Schema for batch submission of latent vectors."""
    
    vectors: List[LatentVectorSubmission] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Batch of latent vectors (max 100 per request)"
    )


class BatchSubmissionResponse(BaseModel):
    """Response for batch submission."""
    
    total_submitted: int
    successful: int
    failed: int
    vector_ids: List[str]
    errors: Optional[List[dict]] = None


# =============================================================================
# Statistics and Aggregation Schemas
# =============================================================================

class HospitalStatistics(BaseModel):
    """Statistics for a single hospital."""
    
    hospital_id: str
    hospital_name: str
    total_submissions: int
    cn_count: int
    emci_count: int
    last_submission: Optional[datetime]


class FederatedStatistics(BaseModel):
    """Aggregated statistics across all hospitals."""
    
    total_hospitals: int
    active_hospitals: int
    total_vectors: int
    cn_total: int
    emci_total: int
    hospitals: List[HospitalStatistics]


class HealthCheck(BaseModel):
    """API health check response."""
    
    status: str = "healthy"
    version: str
    database: str = "connected"
    timestamp: datetime
