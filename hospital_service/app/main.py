"""
QuantumFed - Hospital Service Main Application
==============================================

Local hospital service for privacy-preserving MRI processing.

CRITICAL PRIVACY ARCHITECTURE:
-----------------------------
This service runs LOCALLY at each hospital and handles:
1. Raw MRI image uploads from hospital staff
2. Local preprocessing and normalization
3. Local autoencoder feature extraction (32D)
4. Local PCA dimensionality reduction (32D → 8D)
5. Transmission of ONLY the 8D vectors to the federated server

RAW MRI DATA NEVER LEAVES THIS SERVICE.

The federated server receives only:
- 8-dimensional latent vectors (non-invertible)
- Hashed patient identifiers (one-way hash)
- Classification labels (CN/EMCI)

Author: QuantumFed Team
Version: 0.1.0
"""

from contextlib import asynccontextmanager
from datetime import datetime
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from .config import settings
from .routes import upload, status
from .routes.status import set_pipeline
from .ml import LocalProcessingPipeline

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Templates for web interface
templates = Jinja2Templates(directory="frontend/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    
    Initializes the ML pipeline on startup.
    """
    logger.info("="*60)
    logger.info("QuantumFed Hospital Service Starting...")
    logger.info("="*60)
    logger.info("")
    logger.info("  ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗████████╗██╗   ██╗███╗   ███╗")
    logger.info("  ██╔═══██╗██║   ██║██╔══██╗████╗  ██║╚══██╔══╝██║   ██║████╗ ████║")
    logger.info("  ██║   ██║██║   ██║███████║██╔██╗ ██║   ██║   ██║   ██║██╔████╔██║")
    logger.info("  ██║▄▄ ██║██║   ██║██╔══██║██║╚██╗██║   ██║   ██║   ██║██║╚██╔╝██║")
    logger.info("  ╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║   ██║   ╚██████╔╝██║ ╚═╝ ██║")
    logger.info("   ╚══▀▀═╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝    ╚═════╝ ╚═╝     ╚═╝")
    logger.info("                       HOSPITAL SERVICE")
    logger.info("")
    logger.info("="*60)
    logger.info(f"Hospital: {settings.HOSPITAL_NAME}")
    logger.info(f"Version: {settings.APP_VERSION}")
    logger.info(f"Debug Mode: {settings.DEBUG}")
    logger.info(f"Federated Server: {settings.FEDERATED_SERVER_URL}")
    logger.info("")
    logger.info("🏥 LOCAL PROCESSING MODE")
    logger.info("   • Raw MRI images are processed locally")
    logger.info("   • Only 8D latent vectors are transmitted")
    logger.info("   • Patient IDs are hashed before transmission")
    logger.info("="*60)
    
    # Initialize the processing pipeline
    logger.info("Initializing ML pipeline...")
    try:
        pipeline = LocalProcessingPipeline()
        pipeline.initialize()
        set_pipeline(pipeline)
        logger.info("ML pipeline initialized successfully")
    except Exception as e:
        logger.warning(f"Pipeline initialization failed: {e}")
        logger.warning("Pipeline will be initialized on first request")
    
    yield
    
    # Cleanup on shutdown
    logger.info("Hospital Service shutting down...")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    ## QuantumFed Hospital Service
    
    Local service for privacy-preserving MRI processing.
    
    ### Privacy Architecture
    
    This service implements **local processing** for federated learning:
    
    - 🏥 **Local Processing**: All MRI processing happens here
    - 🔐 **No Raw Data Transmission**: Only 8D latent vectors are sent
    - 🔒 **Hashed Identifiers**: Patient IDs are SHA-256 hashed
    - 📊 **Feature Extraction**: TensorFlow autoencoder + PCA
    
    ### Workflow
    
    ```
    MRI Upload → Preprocess → Autoencoder (32D) → PCA (8D) → Federated Server
    ```
    
    ### Endpoints
    
    - **/upload**: MRI image upload and processing
    - **/status**: Service health and pipeline status
    """,
    openapi_tags=[
        {
            "name": "MRI Upload",
            "description": "Upload and process MRI images locally"
        },
        {
            "name": "Status",
            "description": "Service health and pipeline monitoring"
        }
    ],
    lifespan=lifespan
)


# CORS middleware (for local web interface)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Local service can accept from any origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(upload.router, prefix="/api/v1")
app.include_router(status.router, prefix="/api/v1")


# Mount static files
try:
    app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
except Exception:
    logger.warning("Static files directory not found, skipping mount")


# =============================================================================
# Web Interface Routes
# =============================================================================

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home(request: Request):
    """Render the home page."""
    try:
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "hospital_name": settings.HOSPITAL_NAME,
                "version": settings.APP_VERSION
            }
        )
    except Exception:
        # Fallback if templates not available
        return HTMLResponse(content=f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{settings.APP_NAME}</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }}
                h1 {{ color: #2c3e50; }}
                .info {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; }}
                .privacy {{ background: #d4edda; padding: 20px; border-radius: 8px; margin: 20px 0; }}
                a {{ color: #007bff; text-decoration: none; }}
                code {{ background: #e9ecef; padding: 2px 6px; border-radius: 4px; }}
            </style>
        </head>
        <body>
            <h1>🏥 {settings.APP_NAME}</h1>
            <p>Version: {settings.APP_VERSION}</p>
            
            <div class="info">
                <h3>📡 API Documentation</h3>
                <p><a href="/docs">Swagger UI</a> | <a href="/redoc">ReDoc</a></p>
            </div>
            
            <div class="privacy">
                <h3>🔐 Privacy Mode: ENABLED</h3>
                <ul>
                    <li>Raw MRI images are processed <strong>locally</strong></li>
                    <li>Only 8D latent vectors are transmitted</li>
                    <li>Patient IDs are hashed before transmission</li>
                </ul>
            </div>
            
            <div class="info">
                <h3>🚀 Quick Start</h3>
                <p>1. Upload an MRI image: <code>POST /api/v1/upload/mri</code></p>
                <p>2. Check status: <code>GET /api/v1/status/health</code></p>
                <p>3. Run demo: <code>GET /api/v1/upload/demo</code></p>
            </div>
        </body>
        </html>
        """)


# =============================================================================
# API Information Routes
# =============================================================================

@app.get("/api", tags=["Info"])
async def api_info():
    """API information endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "hospital": settings.HOSPITAL_NAME,
        "status": "running",
        "privacy_mode": "enabled",
        "endpoints": {
            "upload_mri": "/api/v1/upload/mri",
            "upload_simulated": "/api/v1/upload/simulated",
            "status": "/api/v1/status/health",
            "pipeline": "/api/v1/status/pipeline",
            "demo": "/api/v1/upload/demo"
        },
        "federated_server": settings.FEDERATED_SERVER_URL,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health", tags=["Info"])
async def health():
    """Simple health check."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


# Entry point for running directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
