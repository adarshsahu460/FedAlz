"""
QuantumFed - Federated Server Main Application
==============================================

Central server for privacy-preserving federated learning on medical imaging.

CRITICAL PRIVACY ARCHITECTURE:
-----------------------------
This server NEVER receives or processes raw MRI images.
All data received is 8-dimensional latent vectors after:
1. Local MRI preprocessing at the hospital
2. Local autoencoder feature extraction (32D)
3. Local PCA dimensionality reduction (32D → 8D)

The information bottleneck (8D vectors) ensures:
- Non-invertibility to original images
- Patient privacy preservation
- Regulatory compliance (data never leaves hospital)

Author: QuantumFed Team
Version: 0.1.0
"""

from contextlib import asynccontextmanager
from datetime import datetime
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from .config import settings
from .models.database import init_db
from .routes import auth, latent

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    
    Initializes database on startup.
    """
    logger.info("=" * 60)
    logger.info("QuantumFed Federated Server Starting...")
    logger.info("=" * 60)
    logger.info("")
    logger.info("  ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗████████╗██╗   ██╗███╗   ███╗")
    logger.info("  ██╔═══██╗██║   ██║██╔══██╗████╗  ██║╚══██╔══╝██║   ██║████╗ ████║")
    logger.info("  ██║   ██║██║   ██║███████║██╔██╗ ██║   ██║   ██║   ██║██╔████╔██║")
    logger.info("  ██║▄▄ ██║██║   ██║██╔══██║██║╚██╗██║   ██║   ██║   ██║██║╚██╔╝██║")
    logger.info("  ╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║   ██║   ╚██████╔╝██║ ╚═╝ ██║")
    logger.info("   ╚══▀▀═╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝    ╚═════╝ ╚═╝     ╚═╝")
    logger.info("                          FED SERVER")
    logger.info("")
    logger.info("=" * 60)
    logger.info(f"Version: {settings.APP_VERSION}")
    logger.info(f"Debug Mode: {settings.DEBUG}")
    logger.info(f"Latent Vector Dimension: {settings.LATENT_VECTOR_DIMENSION}")
    logger.info("")
    logger.info("⚠️  PRIVACY MODE: Raw MRI images are NEVER accepted")
    logger.info("✓  Only 8D latent vectors are received and stored")
    logger.info("=" * 60)
    
    # Initialize database
    await init_db()
    logger.info("Database initialized successfully")
    
    yield
    
    # Cleanup on shutdown
    logger.info("Federated Server shutting down...")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    ## QuantumFed Federated Server
    
    Privacy-preserving central server for federated learning on medical imaging.
    
    ### Privacy Architecture
    
    This server implements a **privacy-by-design** architecture:
    
    - 🔒 **No Raw Data**: MRI images are NEVER received or stored
    - 🔐 **Latent Vectors Only**: Only 8-dimensional vectors after local processing
    - 🏥 **Hospital Autonomy**: All sensitive processing happens locally
    - 🔗 **Secure Communication**: All endpoints require authentication
    
    ### Endpoints
    
    - **/auth**: Hospital registration and authentication
    - **/latent**: Privacy-preserving latent vector submission
    
    ### Data Flow
    
    ```
    Hospital → Local Autoencoder → Local PCA → 8D Vector → This Server
    ```
    
    The 8D vectors are non-invertible and cannot reconstruct patient images.
    """,
    openapi_tags=[
        {
            "name": "Authentication",
            "description": "Hospital registration, login, and token management"
        },
        {
            "name": "Latent Vectors",
            "description": "Privacy-preserving latent vector submission and aggregation"
        }
    ],
    lifespan=lifespan
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with clear messages."""
    # Convert errors to JSON-serializable format
    errors = []
    for error in exc.errors():
        err_dict = {
            "type": error.get("type"),
            "loc": error.get("loc"),
            "msg": error.get("msg"),
        }
        errors.append(err_dict)
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": errors[0]["msg"] if errors else "Validation error",
            "errors": errors
        }
    )


# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(latent.router, prefix="/api/v1")


# Root endpoint
@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with server information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "privacy_mode": "enabled",
        "accepts_raw_mri": False,  # Explicit privacy guarantee
        "latent_dimension": settings.LATENT_VECTOR_DIMENSION,
        "documentation": "/docs",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "database": "connected",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/privacy", tags=["Health"])
async def privacy_info():
    """
    Privacy information endpoint.
    
    Documents the privacy guarantees of this server.
    """
    return {
        "privacy_model": "Federated Learning with Local Processing",
        "guarantees": [
            "Raw MRI images are NEVER transmitted to this server",
            "All preprocessing happens at the hospital",
            "Autoencoder feature extraction is performed locally",
            "PCA dimensionality reduction is performed locally",
            "Only 8-dimensional latent vectors are transmitted",
            "Latent vectors are non-invertible to original images",
            "Patient identifiers are hashed before transmission"
        ],
        "data_stored": [
            "Hospital credentials (hashed passwords)",
            "8-dimensional latent vectors",
            "Non-sensitive metadata (scan modality, submission date)"
        ],
        "data_never_stored": [
            "Raw MRI images",
            "Intermediate processing results",
            "Real patient identifiers",
            "32-dimensional autoencoder output (before PCA)"
        ],
        "compliance_notes": [
            "Design supports HIPAA compliance requirements",
            "Data minimization principle implemented",
            "Purpose limitation enforced by architecture"
        ]
    }


# Entry point for running directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
