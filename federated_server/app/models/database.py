"""
Database Models and Session Management
======================================

SQLAlchemy ORM models for the federated server.

PRIVACY NOTICE:
--------------
This database stores ONLY:
1. Hospital registration information (credentials, metadata)
2. 8-dimensional latent vectors (output of local Autoencoder + PCA)

NO RAW MRI DATA IS EVER STORED IN THIS DATABASE.

The latent vectors are:
- Compressed from high-dimensional autoencoder output (32D → 8D via PCA)
- Non-invertible back to original images
- Insufficient to reconstruct patient-identifiable information
"""

from datetime import datetime
from typing import AsyncGenerator
import uuid

from sqlalchemy import (
    Column, String, Float, DateTime, Boolean, 
    ForeignKey, Integer, Text, JSON, Index
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship

from ..config import settings


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


class Hospital(Base):
    """
    Hospital registration and authentication model.
    
    Stores hospital credentials and metadata for federated learning participation.
    """
    __tablename__ = "hospitals"
    
    # Primary key - UUID for security (non-enumerable)
    id: str = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Hospital information
    name: str = Column(String(255), nullable=False)
    email: str = Column(String(255), unique=True, nullable=False, index=True)
    location: str = Column(String(255), nullable=True)
    
    # Authentication
    hashed_password: str = Column(String(255), nullable=False)
    is_active: bool = Column(Boolean, default=True)
    is_verified: bool = Column(Boolean, default=False)
    
    # Timestamps
    created_at: datetime = Column(DateTime, default=datetime.utcnow)
    updated_at: datetime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login: datetime = Column(DateTime, nullable=True)
    
    # Statistics (for monitoring federation health)
    total_submissions: int = Column(Integer, default=0)
    
    # Relationships
    latent_vectors = relationship("LatentVector", back_populates="hospital")
    
    def __repr__(self):
        return f"<Hospital(id={self.id}, name={self.name})>"


class LatentVector(Base):
    """
    8-dimensional latent vector storage.
    
    CRITICAL PRIVACY MODEL:
    ----------------------
    This table stores ONLY the 8D latent vectors produced by:
    1. Local MRI preprocessing at the hospital
    2. Local autoencoder feature extraction (32D latent)
    3. Local PCA dimensionality reduction (32D → 8D)
    
    These vectors are:
    - Non-invertible to original MRI images
    - Insufficient for patient re-identification
    - Aggregated across hospitals for downstream classification
    
    The original MRI data NEVER leaves the hospital.
    """
    __tablename__ = "latent_vectors"
    
    # Primary key
    id: str = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Foreign key to hospital
    hospital_id: str = Column(String(36), ForeignKey("hospitals.id"), nullable=False, index=True)
    
    # Anonymous patient identifier (hashed at hospital, not traceable)
    patient_hash: str = Column(String(64), nullable=False)
    
    # The 8-dimensional latent vector
    # Stored as individual columns for efficient querying and validation
    dim_0: float = Column(Float, nullable=False)
    dim_1: float = Column(Float, nullable=False)
    dim_2: float = Column(Float, nullable=False)
    dim_3: float = Column(Float, nullable=False)
    dim_4: float = Column(Float, nullable=False)
    dim_5: float = Column(Float, nullable=False)
    dim_6: float = Column(Float, nullable=False)
    dim_7: float = Column(Float, nullable=False)
    
    # Classification label
    # CN = Cognitively Normal, EMCI = Early Mild Cognitive Impairment
    label: str = Column(String(10), nullable=False, index=True)
    
    # Non-sensitive metadata
    scan_modality: str = Column(String(50), nullable=True)  # e.g., "T1-weighted"
    submission_date: datetime = Column(DateTime, default=datetime.utcnow)
    
    # Processing metadata (for debugging, no sensitive info)
    autoencoder_version: str = Column(String(50), nullable=True)
    pca_explained_variance: float = Column(Float, nullable=True)
    
    # Relationships
    hospital = relationship("Hospital", back_populates="latent_vectors")
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_hospital_label', 'hospital_id', 'label'),
        Index('idx_submission_date', 'submission_date'),
    )
    
    def get_vector(self) -> list[float]:
        """Return the latent vector as a list."""
        return [
            self.dim_0, self.dim_1, self.dim_2, self.dim_3,
            self.dim_4, self.dim_5, self.dim_6, self.dim_7
        ]
    
    def __repr__(self):
        return f"<LatentVector(id={self.id}, hospital={self.hospital_id}, label={self.label})>"


# Database engine and session management
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def init_db():
    """Initialize the database, creating all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency injection for database sessions.
    
    Usage in FastAPI:
        @app.get("/example")
        async def example(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
