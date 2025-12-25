"""
Status and Monitoring Routes
============================

Endpoints for checking pipeline status, health, and statistics.

Author: QuantumFed Team
"""

from datetime import datetime
from typing import Optional
import logging

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from ..config import settings
from ..ml import LocalProcessingPipeline
from ..services.federated_client import get_federated_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/status", tags=["Status"])

# Reference to global pipeline
_pipeline: Optional[LocalProcessingPipeline] = None


def get_pipeline() -> Optional[LocalProcessingPipeline]:
    """Get the pipeline if initialized."""
    global _pipeline
    return _pipeline


def set_pipeline(pipeline: LocalProcessingPipeline):
    """Set the global pipeline reference."""
    global _pipeline
    _pipeline = pipeline


# =============================================================================
# Response Models
# =============================================================================

class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    hospital_name: str
    pipeline_ready: bool
    federated_server_connected: bool
    timestamp: str


class PipelineStatus(BaseModel):
    """Pipeline status response."""
    is_initialized: bool
    autoencoder_loaded: bool
    pca_loaded: bool
    input_shape: list
    latent_dim_before_pca: int
    latent_dim_after_pca: int
    model_version: Optional[str] = None


class FederatedStatus(BaseModel):
    """Federated connection status."""
    server_url: str
    is_authenticated: bool
    hospital_id: Optional[str]
    server_health: dict


# =============================================================================
# Status Endpoints
# =============================================================================

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Check the health of the hospital service."
)
async def health_check():
    """
    Health check endpoint.
    
    Returns service status and component availability.
    """
    pipeline = get_pipeline()
    client = get_federated_client()
    
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        hospital_name=settings.HOSPITAL_NAME,
        pipeline_ready=pipeline.is_initialized if pipeline else False,
        federated_server_connected=client.is_authenticated(),
        timestamp=datetime.now().isoformat()
    )


@router.get(
    "/pipeline",
    response_model=PipelineStatus,
    summary="Pipeline status",
    description="Get the status of the ML processing pipeline."
)
async def pipeline_status():
    """
    Get detailed pipeline status.
    
    Shows whether all ML components are loaded and ready.
    """
    pipeline = get_pipeline()
    
    if pipeline is None:
        return PipelineStatus(
            is_initialized=False,
            autoencoder_loaded=False,
            pca_loaded=False,
            input_shape=list(settings.MRI_TARGET_SIZE),
            latent_dim_before_pca=settings.AUTOENCODER_LATENT_DIM,
            latent_dim_after_pca=settings.PCA_OUTPUT_DIM
        )
    
    return PipelineStatus(
        is_initialized=pipeline.is_initialized,
        autoencoder_loaded=pipeline.autoencoder is not None,
        pca_loaded=pipeline.pca_reducer is not None and pipeline.pca_reducer.is_fitted,
        input_shape=list(settings.MRI_TARGET_SIZE),
        latent_dim_before_pca=settings.AUTOENCODER_LATENT_DIM,
        latent_dim_after_pca=settings.PCA_OUTPUT_DIM,
        model_version=pipeline.model_version
    )


@router.get(
    "/federated",
    response_model=FederatedStatus,
    summary="Federated server connection status",
    description="Check connection to the central federated server."
)
async def federated_status():
    """
    Get federated server connection status.
    
    Shows authentication state and server health.
    """
    client = get_federated_client()
    
    # Check server health
    server_health = await client.health_check()
    
    return FederatedStatus(
        server_url=client.server_url,
        is_authenticated=client.is_authenticated(),
        hospital_id=client.hospital_id,
        server_health=server_health
    )


@router.get(
    "/statistics",
    summary="Get submission statistics",
    description="Get this hospital's submission statistics from the federated server."
)
async def get_statistics():
    """
    Get submission statistics.
    
    Requires authentication with the federated server.
    """
    client = get_federated_client()
    
    if not client.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated with federated server"
        )
    
    try:
        stats = await client.get_my_submissions()
        return stats
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to get statistics: {str(e)}"
        )


@router.get(
    "/privacy",
    summary="Privacy information",
    description="Get information about the privacy guarantees of this service."
)
async def privacy_info():
    """
    Privacy information endpoint.
    
    Documents what data is processed and what is transmitted.
    """
    return {
        "service": "QuantumFed Hospital Service",
        "privacy_model": "Local Processing with Federated Learning",
        "data_processed_locally": [
            "Raw MRI images (DICOM, NIfTI, etc.)",
            "Preprocessed image tensors",
            "32-dimensional autoencoder latent vectors",
            "Patient identifiers (before hashing)"
        ],
        "data_transmitted": [
            "8-dimensional PCA-reduced latent vectors",
            "SHA-256 hashed patient identifiers",
            "Classification labels (CN/EMCI)",
            "Non-sensitive metadata (scan date, modality)"
        ],
        "data_never_transmitted": [
            "Raw MRI images",
            "Original patient identifiers",
            "32-dimensional autoencoder output",
            "Intermediate processing results"
        ],
        "guarantees": [
            "Raw MRI data never leaves hospital network",
            "Patient IDs are one-way hashed before transmission",
            "8D latent vectors cannot reconstruct original images",
            "Decoder model never shared (only encoder output used)",
            "All sensitive processing happens locally"
        ],
        "compliance_notes": [
            "Designed for HIPAA compliance",
            "Data minimization enforced by architecture",
            "Purpose limitation: only classification-relevant features transmitted"
        ]
    }


@router.post(
    "/initialize",
    summary="Initialize the pipeline",
    description="Initialize or reinitialize the ML pipeline."
)
async def initialize_pipeline(force_retrain: bool = False):
    """
    Initialize the processing pipeline.
    
    Loads or trains the autoencoder and PCA models.
    """
    global _pipeline
    
    try:
        _pipeline = LocalProcessingPipeline()
        _pipeline.initialize(force_retrain=force_retrain)
        
        return {
            "status": "initialized",
            "pipeline_info": _pipeline.get_pipeline_info(),
            "message": "Pipeline initialized successfully"
        }
    except Exception as e:
        logger.error(f"Pipeline initialization failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Initialization failed: {str(e)}"
        )
