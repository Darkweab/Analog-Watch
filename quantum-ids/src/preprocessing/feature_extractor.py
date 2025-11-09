"""
Feature extraction from network traffic data.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
import time


class NetworkFeatureExtractor:
    """
    Extract features from network traffic for intrusion detection.
    """
    
    def __init__(self):
        self.feature_names = []
        self.connection_history = defaultdict(list)
        self.time_window = 2.0  # seconds
        
    def extract_basic_features(self, packet: Dict) -> np.ndarray:
        """
        Extract basic features from a network packet.
        
        Args:
            packet: Dictionary containing packet information
            
        Returns:
            Feature vector
        """
        features = []
        
        # Protocol type (encoded)
        protocol_map = {'tcp': 0, 'udp': 1, 'icmp': 2, 'other': 3}
        protocol = packet.get('protocol', 'other').lower()
        features.append(protocol_map.get(protocol, 3))
        
        # Service type
        service_map = {'http': 0, 'https': 1, 'ftp': 2, 'ssh': 3, 'dns': 4, 'smtp': 5, 'other': 6}
        service = packet.get('service', 'other').lower()
        features.append(service_map.get(service, 6))
        
        # Flag
        flag_map = {'SF': 0, 'S0': 1, 'REJ': 2, 'RSTR': 3, 'RSTO': 4, 'SH': 5, 'S1': 6, 'other': 7}
        flag = packet.get('flag', 'other')
        features.append(flag_map.get(flag, 7))
        
        # Duration
        features.append(packet.get('duration', 0))
        
        # Bytes sent and received
        features.append(packet.get('src_bytes', 0))
        features.append(packet.get('dst_bytes', 0))
        
        # Port numbers (normalized)
        features.append(packet.get('src_port', 0) / 65535.0)
        features.append(packet.get('dst_port', 0) / 65535.0)
        
        # Packet count
        features.append(packet.get('packet_count', 1))
        
        # Error indicators
        features.append(packet.get('wrong_fragment', 0))
        features.append(packet.get('urgent', 0))
        
        return np.array(features, dtype=np.float32)
    
    def extract_temporal_features(self, packet: Dict, connection_id: str) -> np.ndarray:
        """
        Extract time-based features from connection history.
        
        Args:
            packet: Current packet
            connection_id: Unique connection identifier
            
        Returns:
            Temporal feature vector
        """
        features = []
        current_time = packet.get('timestamp', time.time())
        
        # Update connection history
        self.connection_history[connection_id].append({
            'timestamp': current_time,
            'bytes': packet.get('src_bytes', 0) + packet.get('dst_bytes', 0)
        })
        
        # Clean old entries
        self._clean_history(connection_id, current_time)
        
        history = self.connection_history[connection_id]
        
        # Connection count in time window
        features.append(len(history))
        
        # Average bytes per connection
        if history:
            avg_bytes = np.mean([h['bytes'] for h in history])
            features.append(avg_bytes)
        else:
            features.append(0)
        
        # Connection rate (connections per second)
        if len(history) > 1:
            time_span = history[-1]['timestamp'] - history[0]['timestamp']
            if time_span > 0:
                features.append(len(history) / time_span)
            else:
                features.append(0)
        else:
            features.append(0)
        
        # Variance in connection timing
        if len(history) > 1:
            timestamps = [h['timestamp'] for h in history]
            time_diffs = np.diff(timestamps)
            features.append(np.var(time_diffs) if len(time_diffs) > 0 else 0)
        else:
            features.append(0)
        
        return np.array(features, dtype=np.float32)
    
    def extract_statistical_features(self, packet: Dict, src_ip: str, dst_ip: str) -> np.ndarray:
        """
        Extract statistical features based on source and destination.
        
        Args:
            packet: Current packet
            src_ip: Source IP address
            dst_ip: Destination IP address
            
        Returns:
            Statistical feature vector
        """
        features = []
        
        # Count connections from same source
        src_connections = [k for k in self.connection_history.keys() if k.startswith(src_ip)]
        features.append(len(src_connections))
        
        # Count connections to same destination
        dst_connections = [k for k in self.connection_history.keys() if k.endswith(dst_ip)]
        features.append(len(dst_connections))
        
        # Service distribution from source
        services = defaultdict(int)
        for conn_id in src_connections:
            if self.connection_history[conn_id]:
                services['default'] += 1
        features.append(len(services))
        
        # Error rate
        error_count = packet.get('serror_rate', 0) + packet.get('rerror_rate', 0)
        features.append(error_count)
        
        # Same service rate
        features.append(packet.get('same_srv_rate', 0))
        
        # Different service rate
        features.append(packet.get('diff_srv_rate', 0))
        
        return np.array(features, dtype=np.float32)
    
    def extract_all_features(self, packet: Dict) -> np.ndarray:
        """
        Extract all features from a packet.
        
        Args:
            packet: Network packet dictionary
            
        Returns:
            Complete feature vector
        """
        src_ip = packet.get('src_ip', '0.0.0.0')
        dst_ip = packet.get('dst_ip', '0.0.0.0')
        connection_id = f"{src_ip}:{packet.get('src_port', 0)}-{dst_ip}:{packet.get('dst_port', 0)}"
        
        # Extract different feature types
        basic = self.extract_basic_features(packet)
        temporal = self.extract_temporal_features(packet, connection_id)
        statistical = self.extract_statistical_features(packet, src_ip, dst_ip)
        
        # Combine all features
        all_features = np.concatenate([basic, temporal, statistical])
        
        return all_features
    
    def _clean_history(self, connection_id: str, current_time: float):
        """Remove old entries from connection history."""
        history = self.connection_history[connection_id]
        cutoff_time = current_time - self.time_window
        
        self.connection_history[connection_id] = [
            h for h in history if h['timestamp'] >= cutoff_time
        ]
    
    def get_feature_dimension(self) -> int:
        """Get the total number of features."""
        # 11 basic + 4 temporal + 6 statistical = 21 features
        return 21
    
    def reset(self):
        """Reset the feature extractor state."""
        self.connection_history.clear()


class FeatureNormalizer:
    """
    Normalize features for neural network input.
    """
    
    def __init__(self):
        self.mean = None
        self.std = None
        self.min_val = None
        self.max_val = None
        
    def fit(self, features: np.ndarray):
        """
        Fit normalizer to feature data.
        
        Args:
            features: Feature matrix (n_samples, n_features)
        """
        self.mean = np.mean(features, axis=0)
        self.std = np.std(features, axis=0) + 1e-8
        self.min_val = np.min(features, axis=0)
        self.max_val = np.max(features, axis=0) + 1e-8
        
    def transform(self, features: np.ndarray, method: str = 'standard') -> np.ndarray:
        """
        Normalize features.
        
        Args:
            features: Feature matrix
            method: Normalization method ('standard' or 'minmax')
            
        Returns:
            Normalized features
        """
        if method == 'standard':
            if self.mean is None or self.std is None:
                return features
            return (features - self.mean) / self.std
        elif method == 'minmax':
            if self.min_val is None or self.max_val is None:
                return features
            return (features - self.min_val) / (self.max_val - self.min_val)
        else:
            return features
    
    def fit_transform(self, features: np.ndarray, method: str = 'standard') -> np.ndarray:
        """
        Fit and transform features.
        
        Args:
            features: Feature matrix
            method: Normalization method
            
        Returns:
            Normalized features
        """
        self.fit(features)
        return self.transform(features, method)
