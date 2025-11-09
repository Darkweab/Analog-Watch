"""
Quantum Neural Network model for intrusion detection.
"""

import numpy as np
import tensorflow as tf
from tensorflow import keras
from typing import Tuple, Optional
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from quantum.quantum_layer import (
    QuantumInspiredLayer,
    QuantumAmplitudeLayer,
    QuantumInterferenceLayer
)


class QuantumNeuralNetwork:
    """
    Hybrid Quantum-Classical Neural Network for intrusion detection.
    """
    
    def __init__(self, input_dim: int, num_classes: int = 2):
        self.input_dim = input_dim
        self.num_classes = num_classes
        self.model = None
        self.history = None
        
    def build_model(self) -> keras.Model:
        """
        Build the quantum neural network architecture.
        
        Returns:
            Compiled Keras model
        """
        inputs = keras.Input(shape=(self.input_dim,), name='input')
        
        # Input normalization
        x = keras.layers.BatchNormalization(name='input_norm')(inputs)
        
        # First quantum-inspired block
        x = QuantumInspiredLayer(units=64, num_qubits=16, name='quantum_1')(x)
        x = keras.layers.BatchNormalization(name='bn_1')(x)
        x = keras.layers.Activation('relu', name='act_1')(x)
        x = keras.layers.Dropout(0.3, name='dropout_1')(x)
        
        # Amplitude amplification
        x = QuantumAmplitudeLayer(amplification_factor=2.0, name='amplitude_1')(x)
        
        # Second quantum-inspired block
        x = QuantumInspiredLayer(units=32, num_qubits=8, name='quantum_2')(x)
        x = keras.layers.BatchNormalization(name='bn_2')(x)
        x = keras.layers.Activation('relu', name='act_2')(x)
        x = keras.layers.Dropout(0.2, name='dropout_2')(x)
        
        # Quantum interference for pattern enhancement
        x = QuantumInterferenceLayer(name='interference')(x)
        
        # Classical dense layers for final classification
        x = keras.layers.Dense(16, activation='relu', name='dense_1')(x)
        x = keras.layers.Dropout(0.2, name='dropout_3')(x)
        
        # Output layer
        if self.num_classes == 2:
            outputs = keras.layers.Dense(1, activation='sigmoid', name='output')(x)
            loss = 'binary_crossentropy'
            metrics = ['accuracy', keras.metrics.Precision(), keras.metrics.Recall()]
        else:
            outputs = keras.layers.Dense(self.num_classes, activation='softmax', name='output')(x)
            loss = 'categorical_crossentropy'
            metrics = ['accuracy']
        
        model = keras.Model(inputs=inputs, outputs=outputs, name='QuantumNeuralNetwork')
        
        # Compile model
        optimizer = keras.optimizers.Adam(learning_rate=0.001)
        model.compile(
            optimizer=optimizer,
            loss=loss,
            metrics=metrics
        )
        
        self.model = model
        return model
    
    def train(self, 
              X_train: np.ndarray, 
              y_train: np.ndarray,
              X_val: Optional[np.ndarray] = None,
              y_val: Optional[np.ndarray] = None,
              epochs: int = 50,
              batch_size: int = 32) -> keras.callbacks.History:
        """
        Train the quantum neural network.
        
        Args:
            X_train: Training features
            y_train: Training labels
            X_val: Validation features
            y_val: Validation labels
            epochs: Number of training epochs
            batch_size: Batch size
            
        Returns:
            Training history
        """
        if self.model is None:
            self.build_model()
        
        # Callbacks
        callbacks = [
            keras.callbacks.EarlyStopping(
                monitor='val_loss' if X_val is not None else 'loss',
                patience=10,
                restore_best_weights=True
            ),
            keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss' if X_val is not None else 'loss',
                factor=0.5,
                patience=5,
                min_lr=1e-6
            )
        ]
        
        # Prepare validation data
        validation_data = None
        if X_val is not None and y_val is not None:
            validation_data = (X_val, y_val)
        
        # Train model
        self.history = self.model.fit(
            X_train, y_train,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )
        
        return self.history
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Make predictions on input data.
        
        Args:
            X: Input features
            
        Returns:
            Predictions
        """
        if self.model is None:
            raise ValueError("Model not built or trained yet")
        
        predictions = self.model.predict(X, verbose=0)
        
        if self.num_classes == 2:
            # Binary classification
            return (predictions > 0.5).astype(int).flatten()
        else:
            # Multi-class classification
            return np.argmax(predictions, axis=1)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        Get prediction probabilities.
        
        Args:
            X: Input features
            
        Returns:
            Prediction probabilities
        """
        if self.model is None:
            raise ValueError("Model not built or trained yet")
        
        return self.model.predict(X, verbose=0)
    
    def evaluate(self, X_test: np.ndarray, y_test: np.ndarray) -> dict:
        """
        Evaluate model performance.
        
        Args:
            X_test: Test features
            y_test: Test labels
            
        Returns:
            Dictionary of metrics
        """
        if self.model is None:
            raise ValueError("Model not built or trained yet")
        
        # Get predictions
        y_pred = self.predict(X_test)
        y_pred_proba = self.predict_proba(X_test)
        
        # Calculate metrics
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
        
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred, average='binary' if self.num_classes == 2 else 'weighted'),
            'recall': recall_score(y_test, y_pred, average='binary' if self.num_classes == 2 else 'weighted'),
            'f1_score': f1_score(y_test, y_pred, average='binary' if self.num_classes == 2 else 'weighted'),
            'confusion_matrix': confusion_matrix(y_test, y_pred).tolist()
        }
        
        return metrics
    
    def save(self, filepath: str):
        """Save model to file."""
        if self.model is None:
            raise ValueError("Model not built yet")
        self.model.save(filepath)
    
    def load(self, filepath: str):
        """Load model from file."""
        # Custom objects for loading
        custom_objects = {
            'QuantumInspiredLayer': QuantumInspiredLayer,
            'QuantumAmplitudeLayer': QuantumAmplitudeLayer,
            'QuantumInterferenceLayer': QuantumInterferenceLayer
        }
        self.model = keras.models.load_model(filepath, custom_objects=custom_objects)
    
    def summary(self):
        """Print model summary."""
        if self.model is None:
            self.build_model()
        self.model.summary()


class EnsembleQuantumNetwork:
    """
    Ensemble of quantum neural networks for improved detection.
    """
    
    def __init__(self, input_dim: int, num_models: int = 3, num_classes: int = 2):
        self.input_dim = input_dim
        self.num_models = num_models
        self.num_classes = num_classes
        self.models = []
        
    def build_ensemble(self):
        """Build ensemble of QNN models."""
        for i in range(self.num_models):
            model = QuantumNeuralNetwork(self.input_dim, self.num_classes)
            model.build_model()
            self.models.append(model)
    
    def train(self, X_train: np.ndarray, y_train: np.ndarray, **kwargs):
        """Train all models in ensemble."""
        if not self.models:
            self.build_ensemble()
        
        for i, model in enumerate(self.models):
            print(f"\nTraining model {i+1}/{self.num_models}")
            model.train(X_train, y_train, **kwargs)
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make ensemble predictions using voting."""
        if not self.models:
            raise ValueError("Ensemble not built or trained yet")
        
        # Get predictions from all models
        predictions = np.array([model.predict(X) for model in self.models])
        
        # Majority voting
        ensemble_pred = np.round(np.mean(predictions, axis=0)).astype(int)
        
        return ensemble_pred
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Get ensemble prediction probabilities."""
        if not self.models:
            raise ValueError("Ensemble not built or trained yet")
        
        # Average probabilities from all models
        probabilities = np.array([model.predict_proba(X) for model in self.models])
        ensemble_proba = np.mean(probabilities, axis=0)
        
        return ensemble_proba
