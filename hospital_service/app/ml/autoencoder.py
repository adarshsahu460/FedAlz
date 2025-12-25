"""
TensorFlow CNN Autoencoder for MRI Feature Extraction
======================================================

This module implements a convolutional autoencoder using TensorFlow/Keras
for extracting latent representations from MRI images.

ARCHITECTURE:
------------
Encoder: Input(128x128x1) → Conv(32) → Conv(64) → Conv(128) → Flatten → Dense(32)
Decoder: Dense(32) → Dense(128*16*16) → Reshape → ConvT(64) → ConvT(32) → ConvT(1)

The latent space is 32-dimensional, which will be further reduced to 8D by PCA.

PRIVACY GUARANTEE:
-----------------
This autoencoder runs LOCALLY at the hospital.
Only the 32D latent vectors (later reduced to 8D) are transmitted.
The decoder is NEVER shared, ensuring raw image reconstruction is impossible
from the transmitted data.

Author: QuantumFed Team
Framework: TensorFlow 2.x (Keras API)
"""

import os
import numpy as np
from pathlib import Path
from typing import Tuple, Optional, List
import logging
import json
from datetime import datetime

# TensorFlow imports (TensorFlow ONLY - no PyTorch)
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model, regularizers
from tensorflow.keras.callbacks import (
    EarlyStopping, 
    ModelCheckpoint, 
    ReduceLROnPlateau,
    TensorBoard
)

from ..config import settings

logger = logging.getLogger(__name__)

# Suppress TensorFlow warnings for cleaner output
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'


class MRIAutoencoder:
    """
    Convolutional Autoencoder for MRI feature extraction.
    
    This autoencoder compresses MRI images into a 32-dimensional latent space,
    which captures essential structural features while discarding patient-specific
    details that could enable re-identification.
    
    The latent vectors are further reduced to 8D by PCA before transmission
    to the federated server.
    
    Architecture Design Decisions:
    - CNN-based: Captures spatial hierarchies in medical images
    - Symmetric encoder-decoder: Standard autoencoder structure
    - 32D latent space: Sufficient for capturing diagnostic features
    - ReLU activations: Sparsity-inducing for interpretable features
    - Batch normalization: Stable training across hospital datasets
    """
    
    VERSION = "1.0.0"
    
    def __init__(
        self,
        input_shape: Tuple[int, int, int] = None,
        latent_dim: int = None,
        model_dir: Path = None
    ):
        """
        Initialize the autoencoder.
        
        Args:
            input_shape: Shape of input images (H, W, C)
            latent_dim: Dimension of latent space
            model_dir: Directory for saving/loading models
        """
        self.input_shape = input_shape or (*settings.MRI_TARGET_SIZE, 1)
        self.latent_dim = latent_dim or settings.AUTOENCODER_LATENT_DIM
        self.model_dir = Path(model_dir or settings.MODEL_DIR)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        # Build models
        self.encoder: Model = None
        self.decoder: Model = None
        self.autoencoder: Model = None
        
        self._build_models()
        
        logger.info(
            f"MRI Autoencoder initialized: "
            f"input_shape={self.input_shape}, latent_dim={self.latent_dim}"
        )
    
    def _build_encoder(self) -> Model:
        """
        Build the encoder network.
        
        Architecture:
        Input (128x128x1) 
        → Conv2D(32, 3x3, stride=2) → BN → ReLU  [64x64x32]
        → Conv2D(64, 3x3, stride=2) → BN → ReLU  [32x32x64]
        → Conv2D(128, 3x3, stride=2) → BN → ReLU [16x16x128]
        → Flatten → Dense(64) → ReLU
        → Dense(latent_dim)  [32]
        
        Returns:
            Keras Model for the encoder
        """
        inputs = keras.Input(shape=self.input_shape, name="encoder_input")
        
        # Convolutional blocks
        x = layers.Conv2D(
            32, kernel_size=3, strides=2, padding="same",
            kernel_regularizer=regularizers.l2(1e-4),
            name="enc_conv1"
        )(inputs)
        x = layers.BatchNormalization(name="enc_bn1")(x)
        x = layers.ReLU(name="enc_relu1")(x)
        
        x = layers.Conv2D(
            64, kernel_size=3, strides=2, padding="same",
            kernel_regularizer=regularizers.l2(1e-4),
            name="enc_conv2"
        )(x)
        x = layers.BatchNormalization(name="enc_bn2")(x)
        x = layers.ReLU(name="enc_relu2")(x)
        
        x = layers.Conv2D(
            128, kernel_size=3, strides=2, padding="same",
            kernel_regularizer=regularizers.l2(1e-4),
            name="enc_conv3"
        )(x)
        x = layers.BatchNormalization(name="enc_bn3")(x)
        x = layers.ReLU(name="enc_relu3")(x)
        
        # Flatten and dense layers
        x = layers.Flatten(name="enc_flatten")(x)
        x = layers.Dense(
            64, 
            kernel_regularizer=regularizers.l2(1e-4),
            name="enc_dense1"
        )(x)
        x = layers.ReLU(name="enc_relu4")(x)
        x = layers.Dropout(0.2, name="enc_dropout")(x)
        
        # Latent space (NO activation - linear for PCA compatibility)
        latent = layers.Dense(
            self.latent_dim,
            name="latent_vector"
        )(x)
        
        encoder = Model(inputs, latent, name="encoder")
        return encoder
    
    def _build_decoder(self) -> Model:
        """
        Build the decoder network.
        
        Architecture:
        Input (32)
        → Dense(64) → ReLU
        → Dense(16*16*128) → ReLU → Reshape [16x16x128]
        → ConvT(64, 3x3, stride=2) → BN → ReLU  [32x32x64]
        → ConvT(32, 3x3, stride=2) → BN → ReLU  [64x64x32]
        → ConvT(1, 3x3, stride=2) → Sigmoid     [128x128x1]
        
        NOTE: The decoder is NEVER shared with the federated server.
        This ensures that even with access to latent vectors, 
        original images cannot be reconstructed.
        
        Returns:
            Keras Model for the decoder
        """
        # Calculate shape after encoding
        # 128 → 64 → 32 → 16 (3 stride-2 convolutions)
        encoded_shape = (16, 16, 128)
        
        latent_inputs = keras.Input(shape=(self.latent_dim,), name="decoder_input")
        
        # Dense layers
        x = layers.Dense(
            64,
            kernel_regularizer=regularizers.l2(1e-4),
            name="dec_dense1"
        )(latent_inputs)
        x = layers.ReLU(name="dec_relu1")(x)
        
        x = layers.Dense(
            np.prod(encoded_shape),
            kernel_regularizer=regularizers.l2(1e-4),
            name="dec_dense2"
        )(x)
        x = layers.ReLU(name="dec_relu2")(x)
        
        # Reshape to start transposed convolutions
        x = layers.Reshape(encoded_shape, name="dec_reshape")(x)
        
        # Transposed convolutional blocks
        x = layers.Conv2DTranspose(
            64, kernel_size=3, strides=2, padding="same",
            kernel_regularizer=regularizers.l2(1e-4),
            name="dec_convt1"
        )(x)
        x = layers.BatchNormalization(name="dec_bn1")(x)
        x = layers.ReLU(name="dec_relu3")(x)
        
        x = layers.Conv2DTranspose(
            32, kernel_size=3, strides=2, padding="same",
            kernel_regularizer=regularizers.l2(1e-4),
            name="dec_convt2"
        )(x)
        x = layers.BatchNormalization(name="dec_bn2")(x)
        x = layers.ReLU(name="dec_relu4")(x)
        
        # Output layer (sigmoid for [0,1] range)
        outputs = layers.Conv2DTranspose(
            1, kernel_size=3, strides=2, padding="same",
            activation="sigmoid",
            name="dec_output"
        )(x)
        
        decoder = Model(latent_inputs, outputs, name="decoder")
        return decoder
    
    def _build_models(self):
        """Build encoder, decoder, and full autoencoder."""
        self.encoder = self._build_encoder()
        self.decoder = self._build_decoder()
        
        # Full autoencoder
        inputs = keras.Input(shape=self.input_shape, name="autoencoder_input")
        latent = self.encoder(inputs)
        outputs = self.decoder(latent)
        self.autoencoder = Model(inputs, outputs, name="autoencoder")
        
        logger.info(f"Encoder parameters: {self.encoder.count_params():,}")
        logger.info(f"Decoder parameters: {self.decoder.count_params():,}")
        logger.info(f"Total parameters: {self.autoencoder.count_params():,}")
    
    def compile(
        self,
        learning_rate: float = 1e-3,
        loss: str = "mse"
    ):
        """
        Compile the autoencoder for training.
        
        Args:
            learning_rate: Initial learning rate
            loss: Loss function (mse recommended for reconstruction)
        """
        optimizer = keras.optimizers.Adam(learning_rate=learning_rate)
        
        self.autoencoder.compile(
            optimizer=optimizer,
            loss=loss,
            metrics=["mae"]
        )
        
        logger.info(f"Autoencoder compiled: lr={learning_rate}, loss={loss}")
    
    def train(
        self,
        x_train: np.ndarray,
        x_val: Optional[np.ndarray] = None,
        epochs: int = None,
        batch_size: int = None,
        save_best: bool = True
    ) -> keras.callbacks.History:
        """
        Train the autoencoder on local data.
        
        The autoencoder learns to compress MRI images into the latent space
        and reconstruct them. The reconstruction quality ensures that the
        latent vectors capture meaningful features.
        
        Args:
            x_train: Training images, shape (N, H, W, C)
            x_val: Validation images (optional)
            epochs: Number of training epochs
            batch_size: Training batch size
            save_best: Whether to save the best model
            
        Returns:
            Training history
        """
        epochs = epochs or settings.AUTOENCODER_EPOCHS
        batch_size = batch_size or settings.AUTOENCODER_BATCH_SIZE
        
        # Prepare validation data
        if x_val is None:
            # Use 10% of training data for validation
            val_split = 0.1
            n_val = int(len(x_train) * val_split)
            indices = np.random.permutation(len(x_train))
            x_val = x_train[indices[:n_val]]
            x_train = x_train[indices[n_val:]]
        
        # Callbacks
        callbacks = [
            EarlyStopping(
                monitor="val_loss",
                patience=10,
                restore_best_weights=True,
                verbose=1
            ),
            ReduceLROnPlateau(
                monitor="val_loss",
                factor=0.5,
                patience=5,
                min_lr=1e-6,
                verbose=1
            )
        ]
        
        if save_best:
            checkpoint_path = self.model_dir / "autoencoder_best.keras"
            callbacks.append(
                ModelCheckpoint(
                    str(checkpoint_path),
                    monitor="val_loss",
                    save_best_only=True,
                    verbose=1
                )
            )
        
        logger.info(
            f"Starting training: {len(x_train)} samples, "
            f"{epochs} epochs, batch_size={batch_size}"
        )
        
        # Train (autoencoder reconstructs input)
        history = self.autoencoder.fit(
            x_train, x_train,  # Input = Target for autoencoder
            validation_data=(x_val, x_val),
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )
        
        # Log final metrics
        final_loss = history.history['loss'][-1]
        final_val_loss = history.history['val_loss'][-1]
        logger.info(
            f"Training complete: loss={final_loss:.4f}, val_loss={final_val_loss:.4f}"
        )
        
        return history
    
    def encode(self, images: np.ndarray) -> np.ndarray:
        """
        Extract latent vectors from images.
        
        This is the core feature extraction method. The output is a 32D
        latent vector that will be further reduced to 8D by PCA before
        transmission to the federated server.
        
        Args:
            images: Input images, shape (N, H, W, C)
            
        Returns:
            Latent vectors, shape (N, latent_dim)
        """
        # Ensure correct shape
        if len(images.shape) == 3:
            images = images[np.newaxis, ...]
        
        latent_vectors = self.encoder.predict(images, verbose=0)
        
        logger.debug(f"Encoded {len(images)} images to shape {latent_vectors.shape}")
        
        return latent_vectors
    
    def decode(self, latent_vectors: np.ndarray) -> np.ndarray:
        """
        Reconstruct images from latent vectors.
        
        NOTE: This method is only used locally for validation.
        The decoder is NEVER shared with the federated server.
        
        Args:
            latent_vectors: Latent vectors, shape (N, latent_dim)
            
        Returns:
            Reconstructed images, shape (N, H, W, C)
        """
        if len(latent_vectors.shape) == 1:
            latent_vectors = latent_vectors[np.newaxis, ...]
        
        reconstructed = self.decoder.predict(latent_vectors, verbose=0)
        
        return reconstructed
    
    def compute_reconstruction_loss(self, images: np.ndarray) -> float:
        """
        Compute reconstruction loss for a batch of images.
        
        Used to validate model quality during training.
        
        Args:
            images: Input images
            
        Returns:
            Mean squared error between input and reconstruction
        """
        reconstructed = self.autoencoder.predict(images, verbose=0)
        mse = np.mean((images - reconstructed) ** 2)
        return float(mse)
    
    def save(self, path: Optional[Path] = None):
        """
        Save the autoencoder models and metadata.
        
        Saves:
        - encoder.keras: Encoder model
        - decoder.keras: Decoder model (kept local only)
        - autoencoder.keras: Full autoencoder
        - metadata.json: Model metadata
        
        Args:
            path: Save directory (default: model_dir)
        """
        save_dir = Path(path or self.model_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # Save models
        self.encoder.save(save_dir / "encoder.keras")
        self.decoder.save(save_dir / "decoder.keras")
        self.autoencoder.save(save_dir / "autoencoder.keras")
        
        # Save metadata
        metadata = {
            "version": self.VERSION,
            "input_shape": self.input_shape,
            "latent_dim": self.latent_dim,
            "encoder_params": self.encoder.count_params(),
            "saved_at": datetime.now().isoformat(),
            "tensorflow_version": tf.__version__
        }
        
        with open(save_dir / "metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Models saved to {save_dir}")
    
    def load(self, path: Optional[Path] = None):
        """
        Load the autoencoder models.
        
        Args:
            path: Load directory (default: model_dir)
        """
        load_dir = Path(path or self.model_dir)
        
        encoder_path = load_dir / "encoder.keras"
        decoder_path = load_dir / "decoder.keras"
        autoencoder_path = load_dir / "autoencoder.keras"
        
        if encoder_path.exists():
            self.encoder = keras.models.load_model(encoder_path)
            logger.info(f"Loaded encoder from {encoder_path}")
        
        if decoder_path.exists():
            self.decoder = keras.models.load_model(decoder_path)
            logger.info(f"Loaded decoder from {decoder_path}")
        
        if autoencoder_path.exists():
            self.autoencoder = keras.models.load_model(autoencoder_path)
            logger.info(f"Loaded autoencoder from {autoencoder_path}")
    
    def summary(self):
        """Print model summaries."""
        print("\n" + "="*60)
        print("ENCODER ARCHITECTURE")
        print("="*60)
        self.encoder.summary()
        
        print("\n" + "="*60)
        print("DECODER ARCHITECTURE (LOCAL ONLY - NEVER SHARED)")
        print("="*60)
        self.decoder.summary()


def create_pretrained_autoencoder(
    n_samples: int = 500,
    epochs: int = 30
) -> MRIAutoencoder:
    """
    Create and train an autoencoder on simulated data.
    
    Convenience function for development and testing.
    
    Args:
        n_samples: Number of simulated samples to generate
        epochs: Training epochs
        
    Returns:
        Trained MRIAutoencoder instance
    """
    from .preprocessing import generate_simulated_mri
    
    logger.info(f"Generating {n_samples} simulated MRI images...")
    
    # Generate training data
    x_train = generate_simulated_mri(batch_size=n_samples)
    
    # Create and train autoencoder
    autoencoder = MRIAutoencoder()
    autoencoder.compile()
    autoencoder.train(x_train, epochs=epochs)
    autoencoder.save()
    
    return autoencoder
