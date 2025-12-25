"""
MRI Preprocessing Module
========================

Handles MRI image loading, normalization, and preprocessing.
Also provides simulated MRI generation for development and testing.

PRIVACY NOTE:
------------
All preprocessing happens LOCALLY at the hospital.
Raw MRI data never leaves this service.

Supported formats:
- NIfTI (.nii, .nii.gz)
- DICOM (.dcm)
- Standard images (.png, .jpg) for testing

Author: QuantumFed Team
"""

import numpy as np
from pathlib import Path
from typing import Union, Tuple, List, Optional
import logging

# Conditional imports for medical imaging formats
try:
    import nibabel as nib
    NIBABEL_AVAILABLE = True
except ImportError:
    NIBABEL_AVAILABLE = False

try:
    import pydicom
    PYDICOM_AVAILABLE = True
except ImportError:
    PYDICOM_AVAILABLE = False

from PIL import Image
import cv2

from ..config import settings

logger = logging.getLogger(__name__)


class MRIPreprocessor:
    """
    MRI image preprocessing pipeline.
    
    Handles loading, normalization, and standardization of MRI images
    to prepare them for the autoencoder.
    
    All processing is performed LOCALLY - no data leaves the hospital.
    """
    
    def __init__(
        self,
        target_size: Tuple[int, int] = None,
        normalize: bool = True,
        augment: bool = False
    ):
        """
        Initialize the preprocessor.
        
        Args:
            target_size: Target image dimensions (height, width)
            normalize: Whether to normalize pixel values to [0, 1]
            augment: Whether to apply data augmentation
        """
        self.target_size = target_size or settings.MRI_TARGET_SIZE
        self.normalize = normalize
        self.augment = augment
        
        logger.info(f"MRI Preprocessor initialized: target_size={self.target_size}")
    
    def load_image(self, path: Union[str, Path]) -> np.ndarray:
        """
        Load an MRI image from file.
        
        Supports:
        - NIfTI format (.nii, .nii.gz)
        - DICOM format (.dcm)
        - Standard images (.png, .jpg) for testing
        
        Args:
            path: Path to the image file
            
        Returns:
            Numpy array of shape (H, W) or (H, W, D) for 3D
        """
        path = Path(path)
        suffix = path.suffix.lower()
        
        # Handle .nii.gz
        if path.name.endswith('.nii.gz'):
            suffix = '.nii.gz'
        
        if suffix in ['.nii', '.nii.gz']:
            return self._load_nifti(path)
        elif suffix == '.dcm':
            return self._load_dicom(path)
        elif suffix in ['.png', '.jpg', '.jpeg']:
            return self._load_standard_image(path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")
    
    def _load_nifti(self, path: Path) -> np.ndarray:
        """Load NIfTI format MRI."""
        if not NIBABEL_AVAILABLE:
            raise ImportError(
                "nibabel is required for NIfTI files. "
                "Install with: pip install nibabel"
            )
        
        img = nib.load(str(path))
        data = img.get_fdata()
        
        # For 3D volumes, take the middle slice
        if len(data.shape) == 3:
            mid_slice = data.shape[2] // 2
            data = data[:, :, mid_slice]
        
        return data.astype(np.float32)
    
    def _load_dicom(self, path: Path) -> np.ndarray:
        """Load DICOM format MRI."""
        if not PYDICOM_AVAILABLE:
            raise ImportError(
                "pydicom is required for DICOM files. "
                "Install with: pip install pydicom"
            )
        
        dcm = pydicom.dcmread(str(path))
        data = dcm.pixel_array.astype(np.float32)
        
        return data
    
    def _load_standard_image(self, path: Path) -> np.ndarray:
        """Load standard image formats (for testing)."""
        img = Image.open(path).convert('L')  # Convert to grayscale
        return np.array(img, dtype=np.float32)
    
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """
        Apply preprocessing pipeline to an image.
        
        Pipeline:
        1. Resize to target dimensions
        2. Normalize to [0, 1] range
        3. Apply optional augmentation
        4. Add channel dimension
        
        Args:
            image: Input image array (H, W)
            
        Returns:
            Preprocessed image of shape (H, W, 1)
        """
        # Resize
        if image.shape[:2] != self.target_size:
            image = cv2.resize(
                image, 
                (self.target_size[1], self.target_size[0]),
                interpolation=cv2.INTER_LINEAR
            )
        
        # Normalize to [0, 1]
        if self.normalize:
            img_min, img_max = image.min(), image.max()
            if img_max - img_min > 0:
                image = (image - img_min) / (img_max - img_min)
            else:
                image = np.zeros_like(image)
        
        # Apply augmentation if enabled
        if self.augment:
            image = self._apply_augmentation(image)
        
        # Add channel dimension
        image = image[..., np.newaxis]
        
        return image.astype(np.float32)
    
    def _apply_augmentation(self, image: np.ndarray) -> np.ndarray:
        """
        Apply data augmentation.
        
        Augmentations applied (randomly):
        - Horizontal flip
        - Small rotation
        - Brightness adjustment
        """
        # Random horizontal flip
        if np.random.random() > 0.5:
            image = np.fliplr(image)
        
        # Random rotation (-10 to +10 degrees)
        if np.random.random() > 0.5:
            angle = np.random.uniform(-10, 10)
            h, w = image.shape[:2]
            M = cv2.getRotationMatrix2D((w/2, h/2), angle, 1.0)
            image = cv2.warpAffine(image, M, (w, h))
        
        # Random brightness
        if np.random.random() > 0.5:
            factor = np.random.uniform(0.9, 1.1)
            image = np.clip(image * factor, 0, 1)
        
        return image
    
    def preprocess_batch(self, images: List[np.ndarray]) -> np.ndarray:
        """
        Preprocess a batch of images.
        
        Args:
            images: List of image arrays
            
        Returns:
            Batch array of shape (N, H, W, 1)
        """
        processed = [self.preprocess(img) for img in images]
        return np.stack(processed, axis=0)
    
    def load_and_preprocess(self, path: Union[str, Path]) -> np.ndarray:
        """
        Load and preprocess an image in one step.
        
        Args:
            path: Path to the image file
            
        Returns:
            Preprocessed image of shape (H, W, 1)
        """
        image = self.load_image(path)
        return self.preprocess(image)


def generate_simulated_mri(
    batch_size: int = 1,
    target_size: Tuple[int, int] = None,
    add_pathology: bool = False,
    seed: Optional[int] = None
) -> np.ndarray:
    """
    Generate simulated MRI-like images for development and testing.
    
    Creates synthetic brain-like images with:
    - Elliptical brain shape
    - Internal structure (ventricles, cortex-like patterns)
    - Gaussian noise
    - Optional simulated pathology regions
    
    NOTE: These are NOT real medical images and should only be used
    for development and testing purposes.
    
    Args:
        batch_size: Number of images to generate
        target_size: Image dimensions (default from settings)
        add_pathology: Whether to add simulated abnormal regions
        seed: Random seed for reproducibility
        
    Returns:
        Batch of simulated MRI images, shape (N, H, W, 1)
    """
    if seed is not None:
        np.random.seed(seed)
    
    target_size = target_size or settings.MRI_TARGET_SIZE
    h, w = target_size
    
    images = []
    
    for _ in range(batch_size):
        # Create base brain shape (ellipse)
        y, x = np.ogrid[:h, :w]
        center_y, center_x = h // 2, w // 2
        
        # Outer brain boundary
        brain_mask = (
            ((x - center_x) / (w * 0.4)) ** 2 + 
            ((y - center_y) / (h * 0.45)) ** 2
        ) < 1
        
        # Inner structure (ventricles - darker regions)
        ventricle_mask = (
            ((x - center_x) / (w * 0.08)) ** 2 + 
            ((y - center_y * 0.9) / (h * 0.15)) ** 2
        ) < 1
        
        # Create base image
        image = np.zeros((h, w), dtype=np.float32)
        
        # Brain tissue (varying intensity)
        brain_intensity = np.random.uniform(0.5, 0.7)
        image[brain_mask] = brain_intensity
        
        # Add cortex-like pattern (outer brain brighter)
        distance_from_edge = np.zeros_like(image)
        for i in range(h):
            for j in range(w):
                if brain_mask[i, j]:
                    dist = np.sqrt(
                        ((i - center_y) / (h * 0.45)) ** 2 +
                        ((j - center_x) / (w * 0.4)) ** 2
                    )
                    distance_from_edge[i, j] = dist
        
        # Cortex is brighter
        cortex = brain_mask & (distance_from_edge > 0.7)
        image[cortex] += np.random.uniform(0.1, 0.2)
        
        # Ventricles are darker
        image[ventricle_mask] = np.random.uniform(0.1, 0.2)
        
        # Add some sulci-like patterns (random dark lines)
        n_sulci = np.random.randint(5, 10)
        for _ in range(n_sulci):
            angle = np.random.uniform(0, 2 * np.pi)
            length = np.random.randint(10, 30)
            start_y = center_y + int(np.random.uniform(-h*0.3, h*0.3))
            start_x = center_x + int(np.random.uniform(-w*0.3, w*0.3))
            
            for l in range(length):
                y_pos = int(start_y + l * np.sin(angle))
                x_pos = int(start_x + l * np.cos(angle))
                if 0 <= y_pos < h and 0 <= x_pos < w and brain_mask[y_pos, x_pos]:
                    image[y_pos, x_pos] *= 0.8
        
        # Add Gaussian noise
        noise = np.random.normal(0, 0.02, (h, w))
        image = np.clip(image + noise, 0, 1)
        
        # Add simulated pathology if requested (for EMCI simulation)
        if add_pathology:
            # Add small abnormal region (hyperintense)
            pathology_y = center_y + np.random.randint(-20, 20)
            pathology_x = center_x + np.random.randint(-30, 30)
            pathology_size = np.random.randint(5, 15)
            
            pathology_mask = (
                ((x - pathology_x) / pathology_size) ** 2 +
                ((y - pathology_y) / pathology_size) ** 2
            ) < 1
            
            pathology_mask = pathology_mask & brain_mask
            image[pathology_mask] = np.random.uniform(0.8, 0.95)
        
        # Add channel dimension
        images.append(image[..., np.newaxis])
    
    return np.array(images, dtype=np.float32)


def generate_dataset(
    n_samples: int = 100,
    cn_ratio: float = 0.5,
    target_size: Tuple[int, int] = None,
    seed: Optional[int] = 42
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate a complete simulated dataset for training.
    
    Creates balanced dataset with:
    - CN (Cognitively Normal): Normal brain patterns
    - EMCI (Early MCI): Brain patterns with simulated abnormalities
    
    Args:
        n_samples: Total number of samples
        cn_ratio: Proportion of CN samples (default 0.5)
        target_size: Image dimensions
        seed: Random seed
        
    Returns:
        Tuple of (images, labels)
        - images: shape (n_samples, H, W, 1)
        - labels: array of "CN" or "EMCI" strings
    """
    if seed is not None:
        np.random.seed(seed)
    
    n_cn = int(n_samples * cn_ratio)
    n_emci = n_samples - n_cn
    
    # Generate CN samples (no pathology)
    cn_images = generate_simulated_mri(
        batch_size=n_cn,
        target_size=target_size,
        add_pathology=False
    )
    
    # Generate EMCI samples (with pathology)
    emci_images = generate_simulated_mri(
        batch_size=n_emci,
        target_size=target_size,
        add_pathology=True
    )
    
    # Combine and create labels
    images = np.concatenate([cn_images, emci_images], axis=0)
    labels = np.array(["CN"] * n_cn + ["EMCI"] * n_emci)
    
    # Shuffle
    indices = np.random.permutation(n_samples)
    images = images[indices]
    labels = labels[indices]
    
    logger.info(f"Generated dataset: {n_cn} CN + {n_emci} EMCI = {n_samples} total")
    
    return images, labels
