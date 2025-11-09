"""
Train the Quantum Neural Network for intrusion detection.
"""

import numpy as np
import sys
import os
from sklearn.model_selection import train_test_split

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from models.qnn_model import QuantumNeuralNetwork
from preprocessing.feature_extractor import NetworkFeatureExtractor, FeatureNormalizer
from utils.data_generator import NetworkDataGenerator


def main():
    print("=" * 60)
    print("Quantum Neural Network Training")
    print("Network Intrusion Detection System")
    print("=" * 60)
    
    # Generate synthetic dataset
    print("\n[1/6] Generating synthetic network traffic data...")
    generator = NetworkDataGenerator(seed=42)
    packets, labels = generator.generate_dataset(
        n_normal=2000,
        n_dos=400,
        n_port_scan=400,
        n_brute_force=300,
        n_probe=300
    )
    
    print(f"Generated {len(packets)} samples")
    print(f"Normal traffic: {labels.count(0)}")
    print(f"Attack traffic: {labels.count(1)}")
    
    # Save dataset
    data_dir = os.path.join(os.path.dirname(__file__), 'data', 'processed')
    os.makedirs(data_dir, exist_ok=True)
    dataset_path = os.path.join(data_dir, 'training_data.csv')
    generator.save_dataset(packets, labels, dataset_path)
    
    # Extract features
    print("\n[2/6] Extracting features from network packets...")
    extractor = NetworkFeatureExtractor()
    features_list = []
    
    for packet in packets:
        features = extractor.extract_all_features(packet)
        features_list.append(features)
    
    X = np.array(features_list)
    y = np.array(labels)
    
    print(f"Feature matrix shape: {X.shape}")
    print(f"Labels shape: {y.shape}")
    
    # Normalize features
    print("\n[3/6] Normalizing features...")
    normalizer = FeatureNormalizer()
    X_normalized = normalizer.fit_transform(X, method='standard')
    
    # Split dataset
    print("\n[4/6] Splitting dataset...")
    X_train, X_test, y_train, y_test = train_test_split(
        X_normalized, y, test_size=0.2, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train, y_train, test_size=0.2, random_state=42, stratify=y_train
    )
    
    print(f"Training set: {X_train.shape[0]} samples")
    print(f"Validation set: {X_val.shape[0]} samples")
    print(f"Test set: {X_test.shape[0]} samples")
    
    # Build and train model
    print("\n[5/6] Building and training Quantum Neural Network...")
    input_dim = X_train.shape[1]
    qnn = QuantumNeuralNetwork(input_dim=input_dim, num_classes=2)
    
    print("\nModel Architecture:")
    qnn.summary()
    
    print("\nTraining model...")
    history = qnn.train(
        X_train, y_train,
        X_val, y_val,
        epochs=30,
        batch_size=32
    )
    
    # Evaluate model
    print("\n[6/6] Evaluating model on test set...")
    metrics = qnn.evaluate(X_test, y_test)
    
    print("\n" + "=" * 60)
    print("EVALUATION RESULTS")
    print("=" * 60)
    print(f"Accuracy:  {metrics['accuracy']:.4f}")
    print(f"Precision: {metrics['precision']:.4f}")
    print(f"Recall:    {metrics['recall']:.4f}")
    print(f"F1-Score:  {metrics['f1_score']:.4f}")
    print("\nConfusion Matrix:")
    print(np.array(metrics['confusion_matrix']))
    
    # Save model
    model_dir = os.path.join(os.path.dirname(__file__), 'data', 'models')
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, 'qnn_model.keras')
    qnn.save(model_path)
    print(f"\nModel saved to: {model_path}")
    
    # Save normalizer parameters
    normalizer_path = os.path.join(model_dir, 'normalizer.npz')
    np.savez(normalizer_path, 
             mean=normalizer.mean, 
             std=normalizer.std,
             min_val=normalizer.min_val,
             max_val=normalizer.max_val)
    print(f"Normalizer saved to: {normalizer_path}")
    
    print("\n" + "=" * 60)
    print("Training completed successfully!")
    print("=" * 60)
    
    return qnn, normalizer, metrics


if __name__ == "__main__":
    main()
