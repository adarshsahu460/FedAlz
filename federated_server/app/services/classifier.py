"""
Classical SVM Classifier Service
=================================

Trains and predicts using SVM on 8D latent vectors.
This runs on the FEDERATED SERVER - never sees raw MRI data.

Pipeline:
---------
1. Receive 8D latent vectors from hospitals
2. Apply RBF kernel feature mapping
3. Train SVM classifier (CN vs EMCI)
4. Return predictions

The RBF (Radial Basis Function) kernel implicitly maps
8D vectors to infinite-dimensional space for better separation.
"""

import numpy as np
from typing import List, Tuple, Optional, Dict, Any
import pickle
import logging
from pathlib import Path
from datetime import datetime

from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

logger = logging.getLogger(__name__)


class LatentVectorClassifier:
    """
    SVM Classifier for 8D latent vectors.
    
    Architecture:
    ------------
    Input: 8D latent vector from hospital's autoencoder + PCA
    Feature Map: RBF kernel (γ = 1/8 = 0.125)
    Classifier: Support Vector Machine with soft margin
    Output: Binary classification (CN=0, EMCI=1)
    
    The RBF kernel computes:
        K(x, x') = exp(-γ ||x - x'||²)
    
    This implicitly maps to infinite dimensions, allowing
    non-linear decision boundaries in the original 8D space.
    """
    
    def __init__(
        self,
        kernel: str = 'rbf',
        C: float = 1.0,
        gamma: str = 'scale',
        model_path: Optional[str] = None
    ):
        """
        Initialize the classifier.
        
        Args:
            kernel: Kernel type ('rbf', 'linear', 'poly')
            C: Regularization parameter (soft margin)
            gamma: Kernel coefficient ('scale', 'auto', or float)
            model_path: Path to save/load model
        """
        self.kernel = kernel
        self.C = C
        self.gamma = gamma
        self.model_path = model_path or "./models/svm_classifier.pkl"
        
        # Initialize components
        self.scaler = StandardScaler()
        self.classifier = SVC(
            kernel=kernel,
            C=C,
            gamma=gamma,
            probability=True,  # Enable probability estimates
            random_state=42
        )
        
        # Training state
        self.is_trained = False
        self.training_stats: Dict[str, Any] = {}
        self.label_map = {'CN': 0, 'EMCI': 1}
        self.inverse_label_map = {0: 'CN', 1: 'EMCI'}
        
        logger.info(f"Classifier initialized: kernel={kernel}, C={C}, gamma={gamma}")
    
    def _encode_labels(self, labels: List[str]) -> np.ndarray:
        """Convert string labels to integers."""
        return np.array([self.label_map.get(l, 0) for l in labels])
    
    def _decode_labels(self, labels: np.ndarray) -> List[str]:
        """Convert integer labels to strings."""
        return [self.inverse_label_map.get(int(l), 'CN') for l in labels]
    
    def train(
        self,
        latent_vectors: List[List[float]],
        labels: List[str],
        test_size: float = 0.2
    ) -> Dict[str, Any]:
        """
        Train the SVM classifier on latent vectors.
        
        Args:
            latent_vectors: List of 8D vectors from hospitals
            labels: List of labels ('CN' or 'EMCI')
            test_size: Fraction for test split
            
        Returns:
            Training statistics and metrics
        """
        logger.info(f"Training SVM on {len(latent_vectors)} samples...")
        
        # Convert to numpy arrays
        X = np.array(latent_vectors)
        y = self._encode_labels(labels)
        
        # Validate dimensions
        if X.shape[1] != 8:
            raise ValueError(f"Expected 8D vectors, got {X.shape[1]}D")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train SVM
        self.classifier.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = self.classifier.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Cross-validation
        cv_scores = cross_val_score(
            self.classifier, 
            self.scaler.transform(X), 
            y, 
            cv=5
        )
        
        # Store stats
        self.training_stats = {
            'num_samples': len(latent_vectors),
            'num_train': len(X_train),
            'num_test': len(X_test),
            'accuracy': float(accuracy),
            'cv_mean': float(cv_scores.mean()),
            'cv_std': float(cv_scores.std()),
            'num_support_vectors': int(sum(self.classifier.n_support_)),
            'class_distribution': {
                'CN': int(sum(y == 0)),
                'EMCI': int(sum(y == 1))
            },
            'trained_at': datetime.now().isoformat()
        }
        
        self.is_trained = True
        
        logger.info(f"Training complete: accuracy={accuracy:.4f}, CV={cv_scores.mean():.4f}±{cv_scores.std():.4f}")
        
        return self.training_stats
    
    def predict(
        self,
        latent_vector: List[float]
    ) -> Dict[str, Any]:
        """
        Predict class for a single 8D latent vector.
        
        Args:
            latent_vector: 8D vector from hospital
            
        Returns:
            Prediction with confidence scores
        """
        if not self.is_trained:
            raise RuntimeError("Classifier not trained. Call train() first.")
        
        # Validate
        if len(latent_vector) != 8:
            raise ValueError(f"Expected 8D vector, got {len(latent_vector)}D")
        
        # Prepare input
        X = np.array(latent_vector).reshape(1, -1)
        X_scaled = self.scaler.transform(X)
        
        # Predict
        prediction = self.classifier.predict(X_scaled)[0]
        probabilities = self.classifier.predict_proba(X_scaled)[0]
        
        return {
            'prediction': self.inverse_label_map[int(prediction)],
            'confidence': float(max(probabilities)),
            'probabilities': {
                'CN': float(probabilities[0]),
                'EMCI': float(probabilities[1])
            }
        }
    
    def predict_batch(
        self,
        latent_vectors: List[List[float]]
    ) -> List[Dict[str, Any]]:
        """Predict for multiple vectors."""
        return [self.predict(v) for v in latent_vectors]
    
    def save(self, path: Optional[str] = None) -> str:
        """Save model to disk."""
        save_path = path or self.model_path
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        
        model_data = {
            'scaler': self.scaler,
            'classifier': self.classifier,
            'is_trained': self.is_trained,
            'training_stats': self.training_stats,
            'config': {
                'kernel': self.kernel,
                'C': self.C,
                'gamma': self.gamma
            }
        }
        
        with open(save_path, 'wb') as f:
            pickle.dump(model_data, f)
        
        logger.info(f"Model saved to {save_path}")
        return save_path
    
    def load(self, path: Optional[str] = None) -> bool:
        """Load model from disk."""
        load_path = path or self.model_path
        
        if not Path(load_path).exists():
            logger.warning(f"Model not found at {load_path}")
            return False
        
        with open(load_path, 'rb') as f:
            model_data = pickle.load(f)
        
        self.scaler = model_data['scaler']
        self.classifier = model_data['classifier']
        self.is_trained = model_data['is_trained']
        self.training_stats = model_data['training_stats']
        
        logger.info(f"Model loaded from {load_path}")
        return True
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the model."""
        return {
            'kernel': self.kernel,
            'C': self.C,
            'gamma': self.gamma,
            'is_trained': self.is_trained,
            'training_stats': self.training_stats if self.is_trained else None,
            'feature_dimension': 8,
            'classes': ['CN', 'EMCI']
        }


# Singleton instance for the federated server
_classifier_instance: Optional[LatentVectorClassifier] = None


def get_classifier() -> LatentVectorClassifier:
    """Get or create the global classifier instance."""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = LatentVectorClassifier()
        # Try to load existing model
        _classifier_instance.load()
    return _classifier_instance
