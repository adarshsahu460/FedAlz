"""
Local Processing Pipeline
=========================

End-to-end pipeline for processing MRI images locally at the hospital.

COMPLETE PIPELINE:
-----------------
1. MRI Upload → Preprocessing → Normalized Tensor
2. Normalized Tensor → Autoencoder → 32D Latent Vector
3. 32D Latent Vector → PCA → 8D Reduced Vector
4. 8D Vector → Federated Server (ONLY THIS LEAVES THE HOSPITAL)

This pipeline ensures that all sensitive processing happens locally.
Only the final 8D vectors are transmitted.

Author: QuantumFed Team
"""

import numpy as np
from pathlib import Path
from typing import Tuple, List, Dict, Any, Optional, Union
import logging
import hashlib
from datetime import datetime

from .preprocessing import MRIPreprocessor, generate_dataset
from .autoencoder import MRIAutoencoder
from .pca_reducer import PCAReducer
from ..config import settings

logger = logging.getLogger(__name__)


class LocalProcessingPipeline:
    """
    Complete local processing pipeline for MRI → 8D latent vector.
    
    This pipeline orchestrates:
    1. MRI preprocessing
    2. Autoencoder feature extraction (32D)
    3. PCA dimensionality reduction (8D)
    
    PRIVACY GUARANTEE:
    -----------------
    - Raw MRI images are processed locally
    - Intermediate representations (32D) stay local
    - Only 8D vectors are prepared for transmission
    - Patient IDs are hashed before any output
    
    Usage:
        pipeline = LocalProcessingPipeline()
        pipeline.initialize()  # Load or train models
        
        # Process single image
        result = pipeline.process_image(image, patient_id, label)
        
        # Process batch
        results = pipeline.process_batch(images, patient_ids, labels)
    """
    
    def __init__(
        self,
        model_dir: Path = None,
        auto_train: bool = True
    ):
        """
        Initialize the pipeline.
        
        Args:
            model_dir: Directory for model storage
            auto_train: Whether to auto-train models if not found
        """
        self.model_dir = Path(model_dir or settings.MODEL_DIR)
        self.auto_train = auto_train
        
        # Components
        self.preprocessor: Optional[MRIPreprocessor] = None
        self.autoencoder: Optional[MRIAutoencoder] = None
        self.pca_reducer: Optional[PCAReducer] = None
        
        # State
        self.is_initialized = False
        self.model_version = "1.0.0"
        
        logger.info("Local Processing Pipeline created")
    
    def initialize(self, force_retrain: bool = False):
        """
        Initialize the pipeline components.
        
        Attempts to load existing models, or trains new ones if:
        - Models not found and auto_train is True
        - force_retrain is True
        
        Args:
            force_retrain: Force retraining even if models exist
        """
        logger.info("="*60)
        logger.info("Initializing Local Processing Pipeline")
        logger.info("="*60)
        
        # Initialize preprocessor
        self.preprocessor = MRIPreprocessor(
            target_size=settings.MRI_TARGET_SIZE,
            normalize=True
        )
        logger.info("✓ Preprocessor initialized")
        
        # Initialize/load autoencoder
        self.autoencoder = MRIAutoencoder(
            input_shape=(*settings.MRI_TARGET_SIZE, 1),
            latent_dim=settings.AUTOENCODER_LATENT_DIM,
            model_dir=self.model_dir
        )
        
        autoencoder_path = self.model_dir / "autoencoder.keras"
        if autoencoder_path.exists() and not force_retrain:
            self.autoencoder.load()
            logger.info("✓ Autoencoder loaded from disk")
        elif self.auto_train:
            self._train_autoencoder()
            logger.info("✓ Autoencoder trained and saved")
        else:
            logger.warning("⚠ Autoencoder not loaded (no model found)")
        
        # Initialize/load PCA reducer
        self.pca_reducer = PCAReducer(
            n_components=settings.PCA_OUTPUT_DIM,
            model_dir=self.model_dir
        )
        
        pca_path = self.model_dir / "pca_model.pkl"
        if pca_path.exists() and not force_retrain:
            self.pca_reducer.load()
            logger.info("✓ PCA reducer loaded from disk")
        elif self.auto_train:
            self._train_pca()
            logger.info("✓ PCA reducer trained and saved")
        else:
            logger.warning("⚠ PCA reducer not loaded (no model found)")
        
        self.is_initialized = True
        logger.info("="*60)
        logger.info("Pipeline initialization complete")
        logger.info(f"  Input shape: {settings.MRI_TARGET_SIZE}")
        logger.info(f"  Autoencoder latent dim: {settings.AUTOENCODER_LATENT_DIM}")
        logger.info(f"  PCA output dim: {settings.PCA_OUTPUT_DIM}")
        logger.info("="*60)
    
    def _train_autoencoder(self, n_samples: int = 500, epochs: int = 30):
        """Train autoencoder on simulated data."""
        logger.info(f"Training autoencoder on {n_samples} simulated samples...")
        
        # Generate training data
        x_train, _ = generate_dataset(n_samples=n_samples)
        
        # Compile and train
        self.autoencoder.compile(learning_rate=1e-3)
        self.autoencoder.train(x_train, epochs=epochs)
        self.autoencoder.save()
    
    def _train_pca(self, n_samples: int = 500):
        """Train PCA on autoencoder latent vectors."""
        logger.info(f"Training PCA on {n_samples} latent vectors...")
        
        # Generate samples and encode
        x_samples, _ = generate_dataset(n_samples=n_samples)
        latent_vectors = self.autoencoder.encode(x_samples)
        
        # Fit PCA
        self.pca_reducer.fit(latent_vectors)
        self.pca_reducer.save()
    
    def _hash_patient_id(self, patient_id: str) -> str:
        """
        Hash patient ID for privacy.
        
        Creates a one-way SHA-256 hash of the patient identifier.
        The original ID cannot be recovered from the hash.
        
        Args:
            patient_id: Original patient identifier
            
        Returns:
            SHA-256 hash (hex string)
        """
        if settings.HASH_PATIENT_IDS:
            # Add salt for extra security
            salt = settings.SECRET_KEY[:16]
            salted = f"{salt}:{patient_id}"
            return hashlib.sha256(salted.encode()).hexdigest()
        return patient_id
    
    def process_image(
        self,
        image: Union[np.ndarray, str, Path],
        patient_id: str,
        label: str
    ) -> Dict[str, Any]:
        """
        Process a single MRI image through the full pipeline.
        
        PRIVACY: Only the 8D vector is included in the result.
        The original image and intermediate representations are NOT returned.
        
        Args:
            image: MRI image (array or file path)
            patient_id: Patient identifier (will be hashed)
            label: Classification label (CN or EMCI)
            
        Returns:
            Dictionary containing:
            - patient_hash: Hashed patient ID
            - latent_vector: 8D PCA-reduced vector
            - label: Classification label
            - metadata: Processing metadata
        """
        if not self.is_initialized:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")
        
        # Load image if path provided
        if isinstance(image, (str, Path)):
            image = self.preprocessor.load_and_preprocess(image)
        elif len(image.shape) == 2:
            # Preprocess if raw image
            image = self.preprocessor.preprocess(image)
        
        # Ensure batch dimension
        if len(image.shape) == 3:
            image = image[np.newaxis, ...]
        
        # Step 1: Autoencoder encoding (32D)
        latent_32d = self.autoencoder.encode(image)
        
        # Step 2: PCA reduction (8D)
        latent_8d = self.pca_reducer.transform(latent_32d)
        
        # Validate output
        is_valid, validation_msg = self.pca_reducer.validate_output(latent_8d)
        if not is_valid:
            raise ValueError(f"Invalid output: {validation_msg}")
        
        # Hash patient ID
        patient_hash = self._hash_patient_id(patient_id)
        
        # Prepare result (ONLY 8D vector, no intermediate data)
        result = {
            "patient_hash": patient_hash,
            "latent_vector": latent_8d[0].tolist(),  # Convert to list for JSON
            "label": label,
            "metadata": {
                "processed_at": datetime.now().isoformat(),
                "autoencoder_version": self.autoencoder.VERSION,
                "pca_explained_variance": self.pca_reducer.total_explained_variance,
                "input_shape": list(settings.MRI_TARGET_SIZE),
                "latent_dim_before_pca": settings.AUTOENCODER_LATENT_DIM,
                "latent_dim_after_pca": settings.PCA_OUTPUT_DIM
            }
        }
        
        logger.debug(
            f"Processed image for patient {patient_hash[:8]}...: "
            f"label={label}, vector_norm={np.linalg.norm(latent_8d[0]):.4f}"
        )
        
        return result
    
    def process_batch(
        self,
        images: Union[np.ndarray, List[Union[str, Path]]],
        patient_ids: List[str],
        labels: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Process a batch of MRI images.
        
        Args:
            images: Batch of images (array or list of paths)
            patient_ids: List of patient identifiers
            labels: List of classification labels
            
        Returns:
            List of result dictionaries
        """
        if not self.is_initialized:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")
        
        if len(patient_ids) != len(labels):
            raise ValueError("patient_ids and labels must have same length")
        
        # Load and preprocess images if paths
        if isinstance(images, list):
            processed_images = []
            for img in images:
                if isinstance(img, (str, Path)):
                    processed_images.append(
                        self.preprocessor.load_and_preprocess(img)
                    )
                else:
                    processed_images.append(
                        self.preprocessor.preprocess(img)
                    )
            images = np.stack(processed_images, axis=0)
        
        # Ensure 4D
        if len(images.shape) == 3:
            images = images[..., np.newaxis]
        
        # Process through autoencoder
        latent_32d = self.autoencoder.encode(images)
        
        # Process through PCA
        latent_8d = self.pca_reducer.transform(latent_32d)
        
        # Prepare results
        results = []
        for i in range(len(patient_ids)):
            patient_hash = self._hash_patient_id(patient_ids[i])
            
            results.append({
                "patient_hash": patient_hash,
                "latent_vector": latent_8d[i].tolist(),
                "label": labels[i],
                "metadata": {
                    "processed_at": datetime.now().isoformat(),
                    "autoencoder_version": self.autoencoder.VERSION,
                    "pca_explained_variance": self.pca_reducer.total_explained_variance
                }
            })
        
        logger.info(f"Processed batch of {len(results)} images")
        
        return results
    
    def get_pipeline_info(self) -> Dict[str, Any]:
        """Get information about the pipeline configuration."""
        info = {
            "version": self.model_version,
            "is_initialized": self.is_initialized,
            "input_shape": settings.MRI_TARGET_SIZE,
            "autoencoder_latent_dim": settings.AUTOENCODER_LATENT_DIM,
            "pca_output_dim": settings.PCA_OUTPUT_DIM,
            "model_dir": str(self.model_dir)
        }
        
        if self.is_initialized:
            info["autoencoder_version"] = self.autoencoder.VERSION
            info["autoencoder_params"] = self.autoencoder.autoencoder.count_params()
            info["pca_explained_variance"] = self.pca_reducer.total_explained_variance
        
        return info
    
    def validate_model_compatibility(self) -> Tuple[bool, str]:
        """
        Validate that models are compatible.
        
        Checks that autoencoder output matches PCA input dimension.
        """
        if not self.is_initialized:
            return False, "Pipeline not initialized"
        
        if self.autoencoder.latent_dim != self.pca_reducer.input_dim:
            return False, (
                f"Dimension mismatch: autoencoder output={self.autoencoder.latent_dim}, "
                f"PCA input={self.pca_reducer.input_dim}"
            )
        
        return True, "Models are compatible"


def create_demo_pipeline() -> LocalProcessingPipeline:
    """
    Create a demo pipeline for testing.
    
    Initializes and trains models on simulated data.
    
    Returns:
        Initialized LocalProcessingPipeline
    """
    pipeline = LocalProcessingPipeline(auto_train=True)
    pipeline.initialize(force_retrain=True)
    return pipeline
