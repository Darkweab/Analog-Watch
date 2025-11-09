"""
Real-time intrusion detection engine.
"""

import numpy as np
import asyncio
from typing import Dict, List, Optional, Callable
from collections import deque
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.feature_extractor import NetworkFeatureExtractor, FeatureNormalizer
from models.qnn_model import QuantumNeuralNetwork


class IntrusionDetector:
    """
    Real-time network intrusion detection system using Quantum Neural Network.
    """
    
    def __init__(self, model: QuantumNeuralNetwork, threshold: float = 0.5):
        self.model = model
        self.threshold = threshold
        self.feature_extractor = NetworkFeatureExtractor()
        self.normalizer = FeatureNormalizer()
        self.alert_queue = deque(maxlen=1000)
        self.detection_stats = {
            'total_packets': 0,
            'intrusions_detected': 0,
            'false_positives': 0,
            'processing_time': []
        }
        
    def detect(self, packet: Dict) -> Dict:
        """
        Detect intrusion in a single packet.
        
        Args:
            packet: Network packet dictionary
            
        Returns:
            Detection result with alert information
        """
        import time
        start_time = time.time()
        
        # Extract features
        features = self.feature_extractor.extract_all_features(packet)
        
        # Normalize features
        features_normalized = self.normalizer.transform(features.reshape(1, -1))
        
        # Predict using quantum neural network
        prediction_proba = self.model.predict_proba(features_normalized)[0]
        
        if self.model.num_classes == 2:
            intrusion_prob = float(prediction_proba[0] if len(prediction_proba.shape) > 1 else prediction_proba)
        else:
            intrusion_prob = float(np.max(prediction_proba))
        
        is_intrusion = intrusion_prob > self.threshold
        
        # Update statistics
        self.detection_stats['total_packets'] += 1
        if is_intrusion:
            self.detection_stats['intrusions_detected'] += 1
        
        processing_time = time.time() - start_time
        self.detection_stats['processing_time'].append(processing_time)
        
        # Create detection result
        result = {
            'timestamp': datetime.now().isoformat(),
            'packet_info': {
                'src_ip': packet.get('src_ip', 'unknown'),
                'dst_ip': packet.get('dst_ip', 'unknown'),
                'src_port': packet.get('src_port', 0),
                'dst_port': packet.get('dst_port', 0),
                'protocol': packet.get('protocol', 'unknown')
            },
            'is_intrusion': bool(is_intrusion),
            'confidence': float(intrusion_prob),
            'threat_level': self._calculate_threat_level(intrusion_prob),
            'attack_type': self._classify_attack_type(packet, features) if is_intrusion else 'normal',
            'processing_time_ms': processing_time * 1000
        }
        
        # Add to alert queue if intrusion detected
        if is_intrusion:
            self.alert_queue.append(result)
        
        return result
    
    async def detect_async(self, packet: Dict) -> Dict:
        """
        Asynchronous intrusion detection.
        
        Args:
            packet: Network packet dictionary
            
        Returns:
            Detection result
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self.detect, packet)
        return result
    
    def detect_batch(self, packets: List[Dict]) -> List[Dict]:
        """
        Detect intrusions in a batch of packets.
        
        Args:
            packets: List of network packets
            
        Returns:
            List of detection results
        """
        results = []
        
        # Extract features for all packets
        features_list = []
        for packet in packets:
            features = self.feature_extractor.extract_all_features(packet)
            features_list.append(features)
        
        # Batch normalization
        features_array = np.array(features_list)
        features_normalized = self.normalizer.transform(features_array)
        
        # Batch prediction
        predictions = self.model.predict_proba(features_normalized)
        
        # Process results
        for i, packet in enumerate(packets):
            if self.model.num_classes == 2:
                intrusion_prob = float(predictions[i][0] if len(predictions[i].shape) > 0 else predictions[i])
            else:
                intrusion_prob = float(np.max(predictions[i]))
            
            is_intrusion = intrusion_prob > self.threshold
            
            result = {
                'timestamp': datetime.now().isoformat(),
                'packet_info': {
                    'src_ip': packet.get('src_ip', 'unknown'),
                    'dst_ip': packet.get('dst_ip', 'unknown'),
                    'src_port': packet.get('src_port', 0),
                    'dst_port': packet.get('dst_port', 0),
                    'protocol': packet.get('protocol', 'unknown')
                },
                'is_intrusion': bool(is_intrusion),
                'confidence': float(intrusion_prob),
                'threat_level': self._calculate_threat_level(intrusion_prob),
                'attack_type': self._classify_attack_type(packet, features_list[i]) if is_intrusion else 'normal'
            }
            
            results.append(result)
            
            if is_intrusion:
                self.alert_queue.append(result)
                self.detection_stats['intrusions_detected'] += 1
        
        self.detection_stats['total_packets'] += len(packets)
        
        return results
    
    def _calculate_threat_level(self, confidence: float) -> str:
        """Calculate threat level based on confidence."""
        if confidence < 0.6:
            return 'low'
        elif confidence < 0.8:
            return 'medium'
        elif confidence < 0.95:
            return 'high'
        else:
            return 'critical'
    
    def _classify_attack_type(self, packet: Dict, features: np.ndarray) -> str:
        """
        Classify the type of attack based on packet characteristics.
        
        Args:
            packet: Network packet
            features: Extracted features
            
        Returns:
            Attack type classification
        """
        # Simple heuristic-based classification
        protocol = packet.get('protocol', '').lower()
        src_port = packet.get('src_port', 0)
        dst_port = packet.get('dst_port', 0)
        
        # Check for common attack patterns
        if features[0] == 2:  # ICMP
            return 'dos_icmp'
        
        if features[8] > 100:  # High packet count
            return 'dos_flood'
        
        if dst_port in [22, 23, 3389]:  # SSH, Telnet, RDP
            return 'brute_force'
        
        if features[2] == 1:  # S0 flag (connection attempt)
            return 'port_scan'
        
        if protocol == 'tcp' and features[3] < 0.1:  # Short duration
            return 'probe'
        
        # Check temporal features for scanning behavior
        if len(features) > 11 and features[11] > 10:  # High connection count
            return 'network_scan'
        
        return 'unknown_intrusion'
    
    def get_recent_alerts(self, count: int = 10) -> List[Dict]:
        """
        Get recent intrusion alerts.
        
        Args:
            count: Number of recent alerts to retrieve
            
        Returns:
            List of recent alerts
        """
        return list(self.alert_queue)[-count:]
    
    def get_statistics(self) -> Dict:
        """
        Get detection statistics.
        
        Returns:
            Statistics dictionary
        """
        stats = self.detection_stats.copy()
        
        if stats['processing_time']:
            stats['avg_processing_time_ms'] = np.mean(stats['processing_time']) * 1000
            stats['max_processing_time_ms'] = np.max(stats['processing_time']) * 1000
            stats['min_processing_time_ms'] = np.min(stats['processing_time']) * 1000
        else:
            stats['avg_processing_time_ms'] = 0
            stats['max_processing_time_ms'] = 0
            stats['min_processing_time_ms'] = 0
        
        if stats['total_packets'] > 0:
            stats['detection_rate'] = stats['intrusions_detected'] / stats['total_packets']
        else:
            stats['detection_rate'] = 0
        
        # Remove raw processing times from output
        del stats['processing_time']
        
        return stats
    
    def reset_statistics(self):
        """Reset detection statistics."""
        self.detection_stats = {
            'total_packets': 0,
            'intrusions_detected': 0,
            'false_positives': 0,
            'processing_time': []
        }
        self.alert_queue.clear()
    
    def set_threshold(self, threshold: float):
        """
        Set detection threshold.
        
        Args:
            threshold: New threshold value (0-1)
        """
        if 0 <= threshold <= 1:
            self.threshold = threshold
        else:
            raise ValueError("Threshold must be between 0 and 1")


class RealTimeMonitor:
    """
    Real-time monitoring system for continuous intrusion detection.
    """
    
    def __init__(self, detector: IntrusionDetector):
        self.detector = detector
        self.is_running = False
        self.packet_queue = asyncio.Queue()
        self.alert_callbacks = []
        
    def add_alert_callback(self, callback: Callable):
        """Add callback function for alerts."""
        self.alert_callbacks.append(callback)
    
    async def process_packets(self):
        """Process packets from queue continuously."""
        while self.is_running:
            try:
                packet = await asyncio.wait_for(self.packet_queue.get(), timeout=1.0)
                
                # Detect intrusion
                result = await self.detector.detect_async(packet)
                
                # Trigger callbacks if intrusion detected
                if result['is_intrusion']:
                    for callback in self.alert_callbacks:
                        try:
                            if asyncio.iscoroutinefunction(callback):
                                await callback(result)
                            else:
                                callback(result)
                        except Exception as e:
                            print(f"Error in alert callback: {e}")
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"Error processing packet: {e}")
    
    async def add_packet(self, packet: Dict):
        """Add packet to processing queue."""
        await self.packet_queue.put(packet)
    
    async def start(self):
        """Start real-time monitoring."""
        self.is_running = True
        await self.process_packets()
    
    def stop(self):
        """Stop real-time monitoring."""
        self.is_running = False
