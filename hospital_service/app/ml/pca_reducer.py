"""
PCA Dimensionality Reduction Module
===================================

Reduces the 32-dimensional autoencoder latent vectors to 8 dimensions
using Principal Component Analysis (PCA).

PRIVACY ENHANCEMENT:
-------------------
The PCA reduction serves multiple purposes:
1. Bandwidth reduction: 32D → 8D reduces transmission data by 75%
2. Information bottleneck: Further limits reconstruction possibility
3. Noise reduction: PCA focuses on principal components
4. Standardization: Consistent output dimension across hospitals

The PCA transform is fitted LOCALLY at each hospital on their own data.
Only the 8D output vectors are transmitted to the federated server.

Author: QuantumFed Team
"""

import numpy as np
from pathlib import Path
from typing import Tuple, Optional
import logging
import json
import pickle
from datetime import datetime

from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from ..config import settings

logger = logging.getLogger(__name__)


class PCAReducer:
    """
    PCA-based dimensionality reduction for latent vectors.
    
    This class reduces 32D autoencoder latent vectors to 8D for transmission
    to the federated server. The reduction:
    
    1. Applies StandardScaler for normalization
    2. Fits PCA to capture principal components
    3. Reduces dimensionality while preserving variance
    
    The transform is fitted on local hospital data and never shared.
    Only the 8D output is transmitted.
    """
    
    VERSION = "1.0.0"
    
    def __init__(
        self,
        n_components: int = None,
        min_explained_variance: float = None,
        model_dir: Path = None
    ):
        """
        Initialize the PCA reducer.
        
        Args:
            n_components: Number of output dimensions (default: 8)
            min_explained_variance: Minimum variance to retain (for validation)
            model_dir: Directory for saving/loading PCA model
        """
        self.n_components = n_components or settings.PCA_OUTPUT_DIM
        self.min_explained_variance = min_explained_variance or settings.PCA_MIN_EXPLAINED_VARIANCE
        self.model_dir = Path(model_dir or settings.MODEL_DIR)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        # Components
        self.scaler: Optional[StandardScaler] = None
        self.pca: Optional[PCA] = None
        
        # Metadata
        self.is_fitted = False
        self.explained_variance_ratio: Optional[np.ndarray] = None
        self.total_explained_variance: Optional[float] = None
        self.input_dim: Optional[int] = None
        
        logger.info(f"PCA Reducer initialized: n_components={self.n_components}")
    
    def fit(self, latent_vectors: np.ndarray) -> 'PCAReducer':
        """
        Fit the PCA reducer on latent vectors.
        
        This should be called with a representative sample of latent vectors
        from the hospital's local data. The fitted PCA transform is then
        applied to new latent vectors before transmission.
        
        Args:
            latent_vectors: Array of shape (n_samples, latent_dim)
                           Typically 32D autoencoder output
                           
        Returns:
            Self for chaining
        """
        if len(latent_vectors) < self.n_components:
            raise ValueError(
                f"Need at least {self.n_components} samples to fit PCA, "
                f"got {len(latent_vectors)}"
            )
        
        self.input_dim = latent_vectors.shape[1]
        
        # Fit scaler for normalization
        self.scaler = StandardScaler()
        scaled_vectors = self.scaler.fit_transform(latent_vectors)
        
        # Fit PCA
        self.pca = PCA(n_components=self.n_components)
        self.pca.fit(scaled_vectors)
        
        # Store explained variance information
        self.explained_variance_ratio = self.pca.explained_variance_ratio_
        self.total_explained_variance = float(np.sum(self.explained_variance_ratio))
        
        self.is_fitted = True
        
        logger.info(
            f"PCA fitted: {self.input_dim}D → {self.n_components}D, "
            f"explained variance: {self.total_explained_variance:.2%}"
        )
        
        # Warn if explained variance is low
        if self.total_explained_variance < self.min_explained_variance:
            logger.warning(
                f"Low explained variance: {self.total_explained_variance:.2%} < "
                f"{self.min_explained_variance:.2%}. Consider increasing n_components."
            )
        
        return self
    
    def transform(self, latent_vectors: np.ndarray) -> np.ndarray:
        """
        Transform latent vectors to reduced dimension.
        
        This method applies the fitted PCA to reduce 32D latent vectors
        to 8D for transmission to the federated server.
        
        Args:
            latent_vectors: Array of shape (n_samples, latent_dim)
            
        Returns:
            Reduced vectors of shape (n_samples, n_components)
        """
        if not self.is_fitted:
            raise RuntimeError("PCA not fitted. Call fit() first.")
        
        # Ensure 2D
        if len(latent_vectors.shape) == 1:
            latent_vectors = latent_vectors.reshape(1, -1)
        
        # Apply scaler and PCA
        scaled = self.scaler.transform(latent_vectors)
        reduced = self.pca.transform(scaled)
        
        logger.debug(
            f"Transformed {len(latent_vectors)} vectors: "
            f"{latent_vectors.shape[1]}D → {reduced.shape[1]}D"
        )
        
        return reduced
    
    def fit_transform(self, latent_vectors: np.ndarray) -> np.ndarray:
        """
        Fit and transform in one step.
        
        Convenience method for fitting on the same data used for transformation.
        
        Args:
            latent_vectors: Array of shape (n_samples, latent_dim)
            
        Returns:
            Reduced vectors of shape (n_samples, n_components)
        """
        self.fit(latent_vectors)
        return self.transform(latent_vectors)
    
    def inverse_transform(self, reduced_vectors: np.ndarray) -> np.ndarray:
        """
        Inverse transform (approximate reconstruction).
        
        NOTE: This is only used locally for validation.
        The inverse transform is never shared and cannot perfectly
        reconstruct the original vectors due to dimensionality reduction.
        
        Args:
            reduced_vectors: Array of shape (n_samples, n_components)
            
        Returns:
            Approximate reconstruction of shape (n_samples, input_dim)
        """
        if not self.is_fitted:
            raise RuntimeError("PCA not fitted. Call fit() first.")
        
        # Inverse PCA
        reconstructed = self.pca.inverse_transform(reduced_vectors)
        
        # Inverse scaling
        reconstructed = self.scaler.inverse_transform(reconstructed)
        
        return reconstructed
    
    def compute_reconstruction_error(self, latent_vectors: np.ndarray) -> float:
        """
        Compute reconstruction error from PCA reduction.
        
        This measures how much information is lost in the dimensionality
        reduction. Used for validation and monitoring.
        
        Args:
            latent_vectors: Original latent vectors
            
        Returns:
            Mean squared reconstruction error
        """
        reduced = self.transform(latent_vectors)
        reconstructed = self.inverse_transform(reduced)
        
        mse = np.mean((latent_vectors - reconstructed) ** 2)
        return float(mse)
    
    def get_explained_variance_summary(self) -> dict:
        """
        Get a summary of explained variance.
        
        Returns:
            Dictionary with variance statistics
        """
        if not self.is_fitted:
            return {"error": "PCA not fitted"}
        
        return {
            "n_components": self.n_components,
            "input_dim": self.input_dim,
            "explained_variance_ratio": self.explained_variance_ratio.tolist(),
            "cumulative_variance": np.cumsum(self.explained_variance_ratio).tolist(),
            "total_explained_variance": self.total_explained_variance
        }
    
    def save(self, path: Optional[Path] = None):
        """
        Save the fitted PCA model.
        
        Saves:
        - pca_model.pkl: Fitted PCA and scaler
        - pca_metadata.json: Model metadata
        
        Args:
            path: Save directory (default: model_dir)
        """
        if not self.is_fitted:
            raise RuntimeError("Cannot save unfitted PCA. Call fit() first.")
        
        save_dir = Path(path or self.model_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # Save model using pickle
        model_data = {
            "scaler": self.scaler,
            "pca": self.pca,
            "input_dim": self.input_dim
        }
        
        with open(save_dir / "pca_model.pkl", "wb") as f:
            pickle.dump(model_data, f)
        
        # Save metadata as JSON
        metadata = {
            "version": self.VERSION,
            "n_components": self.n_components,
            "input_dim": self.input_dim,
            "total_explained_variance": self.total_explained_variance,
            "explained_variance_ratio": self.explained_variance_ratio.tolist(),
            "saved_at": datetime.now().isoformat()
        }
        
        with open(save_dir / "pca_metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"PCA model saved to {save_dir}")
    
    def load(self, path: Optional[Path] = None):
        """
        Load a fitted PCA model.
        
        Args:
            path: Load directory (default: model_dir)
        """
        load_dir = Path(path or self.model_dir)
        
        model_path = load_dir / "pca_model.pkl"
        metadata_path = load_dir / "pca_metadata.json"
        
        if not model_path.exists():
            raise FileNotFoundError(f"PCA model not found at {model_path}")
        
        # Load model
        with open(model_path, "rb") as f:
            model_data = pickle.load(f)
        
        self.scaler = model_data["scaler"]
        self.pca = model_data["pca"]
        self.input_dim = model_data["input_dim"]
        
        # Load metadata
        if metadata_path.exists():
            with open(metadata_path, "r") as f:
                metadata = json.load(f)
            self.total_explained_variance = metadata.get("total_explained_variance")
            self.explained_variance_ratio = np.array(
                metadata.get("explained_variance_ratio", [])
            )
        
        self.is_fitted = True
        
        logger.info(f"PCA model loaded from {load_dir}")
    
    def validate_output(self, reduced_vectors: np.ndarray) -> Tuple[bool, str]:
        """
        Validate reduced vectors before transmission.
        
        Checks:
        - Correct dimension (8)
        - No NaN or Inf values
        - Values within reasonable bounds
        
        Args:
            reduced_vectors: Reduced vectors to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        # Check dimension
        if reduced_vectors.shape[-1] != self.n_components:
            return False, f"Wrong dimension: {reduced_vectors.shape[-1]} != {self.n_components}"
        
        # Check for NaN/Inf
        if np.any(np.isnan(reduced_vectors)):
            return False, "Contains NaN values"
        
        if np.any(np.isinf(reduced_vectors)):
            return False, "Contains Inf values"
        
        # Check bounds (sanity check)
        max_val = np.max(np.abs(reduced_vectors))
        if max_val > 100:
            return False, f"Values out of expected range: max={max_val}"
        
        return True, "Validation passed"


def create_fitted_reducer(
    latent_vectors: np.ndarray,
    n_components: int = 8
) -> PCAReducer:
    """
    Convenience function to create and fit a PCA reducer.
    
    Args:
        latent_vectors: Training latent vectors
        n_components: Output dimension
        
    Returns:
        Fitted PCAReducer instance
    """
    reducer = PCAReducer(n_components=n_components)
    reducer.fit(latent_vectors)
    reducer.save()
    
    return reducer
