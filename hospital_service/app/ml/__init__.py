"""
Machine Learning Pipeline Package
=================================

Local ML processing for MRI images.

This package contains:
- preprocessing.py: MRI image preprocessing and simulation
- autoencoder.py: TensorFlow/Keras CNN autoencoder
- pca_reducer.py: PCA dimensionality reduction (32D → 8D)
- pipeline.py: End-to-end processing pipeline

ALL PROCESSING HAPPENS LOCALLY - NO RAW DATA LEAVES THE HOSPITAL.
"""

from .preprocessing import MRIPreprocessor, generate_simulated_mri
from .autoencoder import MRIAutoencoder
from .pca_reducer import PCAReducer
from .pipeline import LocalProcessingPipeline

__all__ = [
    "MRIPreprocessor",
    "generate_simulated_mri",
    "MRIAutoencoder", 
    "PCAReducer",
    "LocalProcessingPipeline"
]
