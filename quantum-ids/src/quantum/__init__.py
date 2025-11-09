"""Quantum computing modules for neural network."""

from .quantum_layer import (
    QuantumInspiredLayer,
    QuantumAmplitudeLayer,
    QuantumInterferenceLayer,
    create_quantum_encoder
)
from .quantum_circuit import (
    QuantumFeatureMap,
    QuantumClassifier,
    QuantumEntanglementAnalyzer
)

__all__ = [
    'QuantumInspiredLayer',
    'QuantumAmplitudeLayer',
    'QuantumInterferenceLayer',
    'create_quantum_encoder',
    'QuantumFeatureMap',
    'QuantumClassifier',
    'QuantumEntanglementAnalyzer'
]
