"""
MRI Upload Routes
=================

Endpoints for uploading and processing MRI images locally.

PRIVACY ARCHITECTURE:
--------------------
1. MRI images are uploaded to THIS LOCAL SERVICE (not the federated server)
2. Images are preprocessed locally
3. Features extracted by local autoencoder (32D)
4. PCA reduction to 8D
5. ONLY the 8D vector is sent to the federated server

RAW MRI DATA NEVER LEAVES THIS SERVICE.

Author: QuantumFed Team
"""

import os
import uuid
import shutil
from pathlib import Path
from typing import Optional, List
import logging
import asyncio
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..config import settings
from ..ml import LocalProcessingPipeline, generate_simulated_mri
from ..services.federated_client import get_federated_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["MRI Upload"])

# Global pipeline instance
_pipeline: Optional[LocalProcessingPipeline] = None


def get_pipeline() -> LocalProcessingPipeline:
    """Get or create the processing pipeline."""
    global _pipeline
    if _pipeline is None:
        _pipeline = LocalProcessingPipeline()
        _pipeline.initialize()
    return _pipeline


# =============================================================================
# Request/Response Models
# =============================================================================

class UploadResponse(BaseModel):
    """Response after successful MRI upload and processing."""
    upload_id: str
    patient_hash: str
    label: str
    status: str
    latent_vector_dimension: int
    submitted_to_server: bool
    message: str


class BatchUploadResponse(BaseModel):
    """Response for batch upload."""
    batch_id: str
    total_files: int
    successful: int
    failed: int
    results: List[dict]


class SimulatedUploadRequest(BaseModel):
    """Request for simulated MRI upload (development)."""
    patient_id: str
    label: str  # CN or EMCI
    add_pathology: bool = False


# =============================================================================
# Upload Endpoints
# =============================================================================

@router.post(
    "/mri",
    response_model=UploadResponse,
    summary="Upload and process MRI image",
    description="""
    Upload an MRI image for local processing and federated submission.
    
    **Privacy Workflow:**
    1. Image uploaded to this LOCAL service
    2. Preprocessed locally (resize, normalize)
    3. Feature extraction via local autoencoder (32D)
    4. PCA reduction to 8D
    5. Only 8D vector sent to federated server
    
    **The raw MRI image NEVER leaves this hospital service.**
    
    **Supported formats:**
    - NIfTI (.nii, .nii.gz)
    - DICOM (.dcm)
    - PNG/JPEG (for testing)
    """
)
async def upload_mri(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="MRI image file"),
    patient_id: str = Form(..., description="Patient identifier (will be hashed)"),
    label: str = Form(..., description="Classification label: CN or EMCI"),
    auto_submit: bool = Form(True, description="Auto-submit to federated server")
):
    """
    Upload and process an MRI image.
    
    PRIVACY: Raw MRI stays local. Only 8D vector is transmitted.
    """
    # Validate label
    if label not in ["CN", "EMCI"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Label must be 'CN' or 'EMCI'"
        )
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file.filename.endswith('.nii.gz'):
        file_ext = '.nii.gz'
    
    valid_extensions = {'.nii', '.nii.gz', '.dcm', '.png', '.jpg', '.jpeg'}
    if file_ext not in valid_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file format. Supported: {valid_extensions}"
        )
    
    # Generate upload ID
    upload_id = str(uuid.uuid4())
    
    # Save file temporarily
    temp_path = settings.TEMP_DIR / f"{upload_id}{file_ext}"
    
    try:
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"File saved temporarily: {temp_path}")
        
        # Process through pipeline
        pipeline = get_pipeline()
        result = pipeline.process_image(
            image=temp_path,
            patient_id=patient_id,
            label=label
        )
        
        # Submit to federated server if requested
        submitted = False
        if auto_submit:
            try:
                client = get_federated_client()
                if client.is_authenticated():
                    await client.submit_from_pipeline_result(result)
                    submitted = True
                else:
                    logger.warning("Not authenticated with federated server")
            except Exception as e:
                logger.error(f"Failed to submit to federated server: {e}")
        
        # Clean up temporary file (privacy)
        if settings.AUTO_DELETE_RAW_AFTER_PROCESSING:
            background_tasks.add_task(cleanup_temp_file, temp_path)
        
        return UploadResponse(
            upload_id=upload_id,
            patient_hash=result["patient_hash"],
            label=result["label"],
            status="processed",
            latent_vector_dimension=len(result["latent_vector"]),
            submitted_to_server=submitted,
            message="MRI processed successfully. Only 8D latent vector was transmitted."
        )
        
    except Exception as e:
        # Clean up on error
        if temp_path.exists():
            temp_path.unlink()
        
        logger.error(f"Processing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {str(e)}"
        )


@router.post(
    "/simulated",
    response_model=UploadResponse,
    summary="Process simulated MRI (development)",
    description="""
    Generate and process a simulated MRI image for development/testing.
    
    Creates a synthetic brain-like image and processes it through the
    full pipeline. Useful for testing without real medical data.
    """
)
async def upload_simulated(request: SimulatedUploadRequest):
    """
    Generate and process a simulated MRI image.
    
    For development and testing purposes only.
    """
    # Validate label
    if request.label not in ["CN", "EMCI"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Label must be 'CN' or 'EMCI'"
        )
    
    # Generate simulated MRI
    simulated = generate_simulated_mri(
        batch_size=1,
        add_pathology=request.add_pathology or (request.label == "EMCI")
    )
    
    # Process through pipeline
    pipeline = get_pipeline()
    result = pipeline.process_image(
        image=simulated[0],
        patient_id=request.patient_id,
        label=request.label
    )
    
    # Submit to federated server
    submitted = False
    try:
        client = get_federated_client()
        if client.is_authenticated():
            await client.submit_from_pipeline_result(result)
            submitted = True
    except Exception as e:
        logger.warning(f"Failed to submit to federated server: {e}")
    
    return UploadResponse(
        upload_id=str(uuid.uuid4()),
        patient_hash=result["patient_hash"],
        label=result["label"],
        status="processed",
        latent_vector_dimension=len(result["latent_vector"]),
        submitted_to_server=submitted,
        message="Simulated MRI processed successfully."
    )


@router.post(
    "/batch",
    response_model=BatchUploadResponse,
    summary="Batch upload MRI images",
    description="Upload and process multiple MRI images in one request."
)
async def upload_batch(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    patient_ids: str = Form(..., description="Comma-separated patient IDs"),
    labels: str = Form(..., description="Comma-separated labels (CN/EMCI)")
):
    """
    Process a batch of MRI images.
    
    PRIVACY: All processing is local. Only 8D vectors are transmitted.
    """
    patient_id_list = [p.strip() for p in patient_ids.split(",")]
    label_list = [l.strip() for l in labels.split(",")]
    
    if len(files) != len(patient_id_list) or len(files) != len(label_list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Number of files, patient_ids, and labels must match"
        )
    
    batch_id = str(uuid.uuid4())
    results = []
    successful = 0
    failed = 0
    
    pipeline = get_pipeline()
    client = get_federated_client()
    
    for i, file in enumerate(files):
        try:
            # Save temporarily
            file_ext = Path(file.filename).suffix.lower()
            temp_path = settings.TEMP_DIR / f"{batch_id}_{i}{file_ext}"
            
            with open(temp_path, "wb") as f:
                content = await file.read()
                f.write(content)
            
            # Process
            result = pipeline.process_image(
                image=temp_path,
                patient_id=patient_id_list[i],
                label=label_list[i]
            )
            
            # Submit
            submitted = False
            if client.is_authenticated():
                try:
                    await client.submit_from_pipeline_result(result)
                    submitted = True
                except Exception as e:
                    logger.error(f"Failed to submit: {e}")
            
            results.append({
                "index": i,
                "patient_hash": result["patient_hash"],
                "label": result["label"],
                "submitted": submitted,
                "status": "success"
            })
            successful += 1
            
            # Cleanup
            if settings.AUTO_DELETE_RAW_AFTER_PROCESSING:
                background_tasks.add_task(cleanup_temp_file, temp_path)
                
        except Exception as e:
            results.append({
                "index": i,
                "error": str(e),
                "status": "failed"
            })
            failed += 1
    
    return BatchUploadResponse(
        batch_id=batch_id,
        total_files=len(files),
        successful=successful,
        failed=failed,
        results=results
    )


# =============================================================================
# Helper Functions
# =============================================================================

def cleanup_temp_file(path: Path):
    """Remove temporary file (privacy cleanup)."""
    try:
        if path.exists():
            path.unlink()
            logger.debug(f"Cleaned up temp file: {path}")
    except Exception as e:
        logger.error(f"Failed to cleanup temp file: {e}")


@router.get(
    "/demo",
    summary="Run demo pipeline",
    description="Generate and process demo data for testing."
)
async def run_demo():
    """
    Run a complete demo of the pipeline.
    
    Generates simulated data, processes it, and attempts submission.
    """
    pipeline = get_pipeline()
    
    # Generate demo batch
    demo_results = []
    
    for i in range(5):
        label = "CN" if i % 2 == 0 else "EMCI"
        simulated = generate_simulated_mri(
            batch_size=1,
            add_pathology=(label == "EMCI"),
            seed=42 + i
        )
        
        result = pipeline.process_image(
            image=simulated[0],
            patient_id=f"demo_patient_{i}",
            label=label
        )
        
        demo_results.append({
            "patient_hash": result["patient_hash"][:16] + "...",
            "label": result["label"],
            "latent_vector_norm": sum(x**2 for x in result["latent_vector"]) ** 0.5
        })
    
    return {
        "status": "demo_complete",
        "samples_processed": len(demo_results),
        "pipeline_info": pipeline.get_pipeline_info(),
        "results": demo_results,
        "message": "Demo completed. In production, results would be submitted to federated server."
    }
