"""
Aggregation Service
===================

Handles latent vector storage and aggregation across hospitals.

PRIVACY GUARANTEE:
-----------------
This service ONLY processes 8-dimensional latent vectors.
NO raw MRI data ever touches this service.

The latent vectors received are:
1. Extracted by a local autoencoder at each hospital
2. Reduced from 32D to 8D via PCA locally
3. Transmitted over HTTPS with authentication

These vectors are non-invertible and cannot reconstruct patient images.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
import logging

import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from ..models.database import Hospital, LatentVector
from ..models.schemas import (
    LatentVectorSubmission,
    LatentVectorResponse,
    HospitalStatistics,
    FederatedStatistics
)
from ..config import settings

logger = logging.getLogger(__name__)


class AggregationService:
    """
    Service for aggregating latent vectors across federated hospitals.
    
    CRITICAL: This service never handles raw MRI data.
    All inputs are 8D latent vectors after local Autoencoder + PCA processing.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def store_latent_vector(
        self,
        hospital_id: str,
        submission: LatentVectorSubmission
    ) -> LatentVector:
        """
        Store a single latent vector from a hospital.
        
        PRIVACY NOTES:
        - Only 8D vector is stored (not raw MRI)
        - patient_id is a hash (not real patient identifier)
        - No reconstruction of original data is possible
        
        Args:
            hospital_id: ID of the submitting hospital
            submission: Validated latent vector submission
            
        Returns:
            Stored LatentVector object
        """
        # Additional validation of vector dimension
        if len(submission.latent_vector) != settings.LATENT_VECTOR_DIMENSION:
            raise ValueError(
                f"Invalid vector dimension: expected {settings.LATENT_VECTOR_DIMENSION}, "
                f"got {len(submission.latent_vector)}"
            )
        
        # Create latent vector record
        latent_vector = LatentVector(
            hospital_id=hospital_id,
            patient_hash=submission.patient_id,
            dim_0=submission.latent_vector[0],
            dim_1=submission.latent_vector[1],
            dim_2=submission.latent_vector[2],
            dim_3=submission.latent_vector[3],
            dim_4=submission.latent_vector[4],
            dim_5=submission.latent_vector[5],
            dim_6=submission.latent_vector[6],
            dim_7=submission.latent_vector[7],
            label=submission.label,
            scan_modality=submission.metadata.get("modality") if submission.metadata else None,
            autoencoder_version=submission.autoencoder_version,
            pca_explained_variance=submission.pca_explained_variance
        )
        
        self.db.add(latent_vector)
        
        # Update hospital submission count
        result = await self.db.execute(
            select(Hospital).where(Hospital.id == hospital_id)
        )
        hospital = result.scalar_one_or_none()
        if hospital:
            hospital.total_submissions += 1
        
        await self.db.flush()
        
        # Log submission (without sensitive data)
        logger.info(
            f"Stored latent vector: hospital={hospital_id}, "
            f"label={submission.label}, id={latent_vector.id}"
        )
        
        return latent_vector
    
    async def store_batch(
        self,
        hospital_id: str,
        submissions: List[LatentVectorSubmission]
    ) -> Dict[str, Any]:
        """
        Store a batch of latent vectors.
        
        Args:
            hospital_id: ID of the submitting hospital
            submissions: List of latent vector submissions
            
        Returns:
            Dictionary with success/failure counts and IDs
        """
        successful = []
        failed = []
        
        for idx, submission in enumerate(submissions):
            try:
                vector = await self.store_latent_vector(hospital_id, submission)
                successful.append(vector.id)
            except Exception as e:
                failed.append({
                    "index": idx,
                    "patient_id": submission.patient_id,
                    "error": str(e)
                })
        
        return {
            "total_submitted": len(submissions),
            "successful": len(successful),
            "failed": len(failed),
            "vector_ids": successful,
            "errors": failed if failed else None
        }
    
    async def get_aggregated_vectors(
        self,
        label: Optional[str] = None,
        hospital_id: Optional[str] = None,
        limit: int = 1000
    ) -> np.ndarray:
        """
        Get aggregated latent vectors for downstream processing.
        
        This method retrieves latent vectors for training federated classifiers.
        
        Args:
            label: Optional filter by label (CN or EMCI)
            hospital_id: Optional filter by hospital
            limit: Maximum number of vectors to return
            
        Returns:
            NumPy array of shape (n_samples, 8)
        """
        query = select(LatentVector)
        
        if label:
            query = query.where(LatentVector.label == label)
        if hospital_id:
            query = query.where(LatentVector.hospital_id == hospital_id)
        
        query = query.limit(limit)
        
        result = await self.db.execute(query)
        vectors = result.scalars().all()
        
        if not vectors:
            return np.array([]).reshape(0, 8)
        
        # Convert to numpy array
        data = np.array([v.get_vector() for v in vectors])
        
        return data
    
    async def get_federated_statistics(self) -> FederatedStatistics:
        """
        Get aggregated statistics across all hospitals.
        
        Returns:
            FederatedStatistics object with counts and per-hospital breakdown
        """
        # Get total counts
        total_hospitals = await self.db.execute(
            select(func.count(Hospital.id))
        )
        total_count = total_hospitals.scalar()
        
        active_hospitals = await self.db.execute(
            select(func.count(Hospital.id)).where(Hospital.is_active == True)
        )
        active_count = active_hospitals.scalar()
        
        # Get label counts
        cn_count = await self.db.execute(
            select(func.count(LatentVector.id)).where(LatentVector.label == "CN")
        )
        cn_total = cn_count.scalar()
        
        emci_count = await self.db.execute(
            select(func.count(LatentVector.id)).where(LatentVector.label == "EMCI")
        )
        emci_total = emci_count.scalar()
        
        # Get per-hospital statistics
        hospitals_result = await self.db.execute(select(Hospital))
        hospitals = hospitals_result.scalars().all()
        
        hospital_stats = []
        for hospital in hospitals:
            cn = await self.db.execute(
                select(func.count(LatentVector.id)).where(
                    LatentVector.hospital_id == hospital.id,
                    LatentVector.label == "CN"
                )
            )
            emci = await self.db.execute(
                select(func.count(LatentVector.id)).where(
                    LatentVector.hospital_id == hospital.id,
                    LatentVector.label == "EMCI"
                )
            )
            last_sub = await self.db.execute(
                select(func.max(LatentVector.submission_date)).where(
                    LatentVector.hospital_id == hospital.id
                )
            )
            
            hospital_stats.append(HospitalStatistics(
                hospital_id=hospital.id,
                hospital_name=hospital.name,
                total_submissions=hospital.total_submissions,
                cn_count=cn.scalar() or 0,
                emci_count=emci.scalar() or 0,
                last_submission=last_sub.scalar()
            ))
        
        return FederatedStatistics(
            total_hospitals=total_count or 0,
            active_hospitals=active_count or 0,
            total_vectors=(cn_total or 0) + (emci_total or 0),
            cn_total=cn_total or 0,
            emci_total=emci_total or 0,
            hospitals=hospital_stats
        )
