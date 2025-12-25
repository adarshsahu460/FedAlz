"""
Latent Vector Routes
====================

Endpoints for submitting and querying privacy-preserving latent vectors.

CRITICAL PRIVACY GUARANTEE:
--------------------------
These endpoints ONLY accept 8-dimensional latent vectors.
NO raw MRI images are ever received or processed here.

The latent vectors are:
1. Extracted by local autoencoders at each hospital
2. Reduced from 32D to 8D via local PCA
3. Non-invertible to original patient data

This design ensures that even if the central server is compromised,
no raw medical imaging data can be extracted.
"""

from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from ..models.database import Hospital, get_db
from ..models.schemas import (
    LatentVectorSubmission,
    LatentVectorResponse,
    LatentVectorBatchSubmission,
    BatchSubmissionResponse,
    FederatedStatistics
)
from ..services.aggregation import AggregationService
from ..services.classifier import get_classifier, LatentVectorClassifier
from ..utils.security import get_current_hospital
from ..config import settings

router = APIRouter(prefix="/latent", tags=["Latent Vectors"])


@router.post(
    "/submit",
    response_model=LatentVectorResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a latent vector",
    description="""
    Submit a single 8-dimensional latent vector for federated aggregation.
    
    **Privacy Model:**
    - The vector must be exactly 8 dimensions (after local PCA)
    - The patient_id must be a SHA-256 hash (not real patient identifier)
    - NO raw MRI data is transmitted
    
    **Required Authentication:**
    - Bearer token from /auth/login
    
    **Label Values:**
    - CN: Cognitively Normal
    - EMCI: Early Mild Cognitive Impairment
    """
)
async def submit_latent_vector(
    submission: LatentVectorSubmission,
    current_hospital: Hospital = Depends(get_current_hospital),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit a privacy-preserving latent vector.
    
    PRIVACY: Only 8D vectors are accepted. No raw MRI data.
    """
    # Validate vector dimension (redundant but explicit for security)
    if len(submission.latent_vector) != settings.LATENT_VECTOR_DIMENSION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Latent vector must have exactly {settings.LATENT_VECTOR_DIMENSION} dimensions"
        )
    
    aggregation_service = AggregationService(db)
    
    try:
        vector = await aggregation_service.store_latent_vector(
            hospital_id=current_hospital.id,
            submission=submission
        )
        await db.commit()
        
        return LatentVectorResponse(
            id=vector.id,
            hospital_id=vector.hospital_id,
            patient_hash=vector.patient_hash,
            label=vector.label,
            submission_date=vector.submission_date,
            message="Latent vector successfully stored"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post(
    "/submit/batch",
    response_model=BatchSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit batch of latent vectors",
    description="""
    Submit multiple latent vectors in a single request.
    
    **Limits:**
    - Maximum 100 vectors per batch
    - Each vector must be exactly 8 dimensions
    
    **Response:**
    - Returns count of successful/failed submissions
    - Includes IDs of successfully stored vectors
    - Includes error details for failed submissions
    """
)
async def submit_batch(
    batch: LatentVectorBatchSubmission,
    current_hospital: Hospital = Depends(get_current_hospital),
    db: AsyncSession = Depends(get_db)
):
    """Submit a batch of latent vectors."""
    aggregation_service = AggregationService(db)
    
    result = await aggregation_service.store_batch(
        hospital_id=current_hospital.id,
        submissions=batch.vectors
    )
    
    await db.commit()
    
    return BatchSubmissionResponse(**result)


@router.get(
    "/statistics",
    response_model=FederatedStatistics,
    summary="Get federated statistics",
    description="""
    Get aggregated statistics across all participating hospitals.
    
    **Returns:**
    - Total number of hospitals
    - Total number of latent vectors by label
    - Per-hospital breakdown
    
    **Note:** Only aggregated counts are returned, not the actual vectors.
    """
)
async def get_statistics(
    current_hospital: Hospital = Depends(get_current_hospital),
    db: AsyncSession = Depends(get_db)
):
    """Get federated aggregation statistics."""
    aggregation_service = AggregationService(db)
    return await aggregation_service.get_federated_statistics()


@router.get(
    "/my-submissions",
    summary="Get hospital's submission count",
    description="Get the current hospital's submission statistics."
)
async def get_my_submissions(
    current_hospital: Hospital = Depends(get_current_hospital),
    db: AsyncSession = Depends(get_db)
):
    """Get current hospital's submission count."""
    from sqlalchemy import select, func
    from ..models.database import LatentVector
    
    cn_count = await db.execute(
        select(func.count(LatentVector.id)).where(
            LatentVector.hospital_id == current_hospital.id,
            LatentVector.label == "CN"
        )
    )
    
    emci_count = await db.execute(
        select(func.count(LatentVector.id)).where(
            LatentVector.hospital_id == current_hospital.id,
            LatentVector.label == "EMCI"
        )
    )
    
    return {
        "hospital_id": current_hospital.id,
        "hospital_name": current_hospital.name,
        "total_submissions": current_hospital.total_submissions,
        "cn_count": cn_count.scalar() or 0,
        "emci_count": emci_count.scalar() or 0
    }


# =============================================================================
# PRIVACY ENFORCEMENT ENDPOINTS
# =============================================================================

@router.post(
    "/raw-upload",
    status_code=status.HTTP_403_FORBIDDEN,
    include_in_schema=True,
    summary="[DISABLED] Raw image upload",
    description="""
    ⚠️ **THIS ENDPOINT IS INTENTIONALLY DISABLED**
    
    Raw MRI image uploads are NOT supported on the central server.
    This endpoint exists only to explicitly reject any attempt to 
    upload raw medical imaging data.
    
    **For MRI uploads:**
    Use the hospital's LOCAL service at port 8001, which will:
    1. Preprocess the image locally
    2. Extract features using a local autoencoder
    3. Apply PCA dimensionality reduction
    4. Submit ONLY the 8D latent vector to this server
    """
)
async def reject_raw_upload():
    """
    PRIVACY: Raw image uploads are NOT allowed on the federated server.
    
    This endpoint exists to explicitly reject any raw image upload attempts
    and direct users to the correct workflow.
    """
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={
            "error": "Raw image uploads are not allowed on the federated server",
            "reason": "Privacy-preserving design requires local processing",
            "solution": "Upload images to your hospital's local service (port 8001)",
            "workflow": [
                "1. Upload MRI to local hospital service",
                "2. Local autoencoder extracts features",
                "3. Local PCA reduces to 8 dimensions",
                "4. Only 8D vector is sent to federated server"
            ]
        }
    )


# =============================================================================
# SVM CLASSIFIER ENDPOINTS
# =============================================================================

class PredictionRequest(BaseModel):
    """Request for single prediction."""
    latent_vector: List[float] = Field(
        ...,
        min_length=8,
        max_length=8,
        description="8D latent vector from hospital processing"
    )


class PredictionResponse(BaseModel):
    """Response with prediction and confidence."""
    prediction: str
    confidence: float
    probabilities: dict


class TrainRequest(BaseModel):
    """Request to train the classifier."""
    min_samples: int = Field(default=10, description="Minimum samples required to train")


class TrainResponse(BaseModel):
    """Response with training statistics."""
    success: bool
    message: str
    stats: Optional[dict] = None


@router.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Predict CN/EMCI from latent vector",
    description="""
    Classify a patient as CN (Cognitively Normal) or EMCI (Early MCI)
    based on their 8D latent vector.
    
    **Pipeline:**
    1. Receive 8D latent vector (already processed locally)
    2. Apply RBF kernel feature mapping
    3. Run SVM classifier
    4. Return prediction with confidence
    
    **Note:** The classifier must be trained first using /train endpoint.
    """
)
async def predict(
    request: PredictionRequest,
    current_hospital: Hospital = Depends(get_current_hospital)
):
    """Predict CN/EMCI using SVM classifier."""
    classifier = get_classifier()
    
    if not classifier.is_trained:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Classifier not trained. Submit more vectors and call /train first."
        )
    
    try:
        result = classifier.predict(request.latent_vector)
        return PredictionResponse(**result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post(
    "/train",
    response_model=TrainResponse,
    summary="Train the SVM classifier",
    description="""
    Train the SVM classifier on all collected latent vectors.
    
    **Requirements:**
    - Minimum 10 vectors (configurable)
    - At least 2 samples from each class (CN and EMCI)
    
    **Process:**
    1. Fetch all latent vectors from database
    2. Standardize features (zero mean, unit variance)
    3. Train RBF-kernel SVM with soft margin
    4. Perform 5-fold cross-validation
    5. Save trained model
    
    **Returns:**
    - Training accuracy
    - Cross-validation scores
    - Number of support vectors
    """
)
async def train_classifier(
    request: TrainRequest = TrainRequest(),
    current_hospital: Hospital = Depends(get_current_hospital),
    db: AsyncSession = Depends(get_db)
):
    """Train the SVM classifier on stored latent vectors."""
    from sqlalchemy import select
    from ..models.database import LatentVector
    
    # Fetch all latent vectors
    result = await db.execute(select(LatentVector))
    vectors = result.scalars().all()
    
    if len(vectors) < request.min_samples:
        return TrainResponse(
            success=False,
            message=f"Need at least {request.min_samples} samples, got {len(vectors)}"
        )
    
    # Prepare training data
    X = [v.latent_vector for v in vectors]
    y = [v.label for v in vectors]
    
    # Check class balance
    cn_count = sum(1 for label in y if label == 'CN')
    emci_count = sum(1 for label in y if label == 'EMCI')
    
    if cn_count < 2 or emci_count < 2:
        return TrainResponse(
            success=False,
            message=f"Need at least 2 samples per class. Got CN={cn_count}, EMCI={emci_count}"
        )
    
    # Train classifier
    classifier = get_classifier()
    
    try:
        stats = classifier.train(X, y)
        classifier.save()
        
        return TrainResponse(
            success=True,
            message=f"Classifier trained on {len(vectors)} samples",
            stats=stats
        )
    except Exception as e:
        return TrainResponse(
            success=False,
            message=f"Training failed: {str(e)}"
        )


@router.get(
    "/model-info",
    summary="Get classifier model information",
    description="Get information about the current SVM model state."
)
async def get_model_info(
    current_hospital: Hospital = Depends(get_current_hospital)
):
    """Get classifier model information."""
    classifier = get_classifier()
    return classifier.get_model_info()
