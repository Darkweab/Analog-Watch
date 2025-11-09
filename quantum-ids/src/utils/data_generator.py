"""
Generate synthetic network traffic data for training.
"""

import numpy as np
import pandas as pd
from typing import Tuple, List
import random


class NetworkDataGenerator:
    """
    Generate synthetic network traffic data for training the QNN.
    """
    
    def __init__(self, seed: int = 42):
        np.random.seed(seed)
        random.seed(seed)
        
        self.protocols = ['tcp', 'udp', 'icmp']
        self.services = ['http', 'https', 'ftp', 'ssh', 'dns', 'smtp']
        self.flags = ['SF', 'S0', 'REJ', 'RSTR', 'RSTO', 'SH', 'S1']
        
    def generate_normal_traffic(self, n_samples: int) -> List[dict]:
        """Generate normal network traffic samples."""
        samples = []
        
        for _ in range(n_samples):
            packet = {
                'src_ip': self._random_ip(),
                'dst_ip': self._random_ip(),
                'src_port': random.randint(1024, 65535),
                'dst_port': random.choice([80, 443, 22, 21, 53, 25]),
                'protocol': random.choice(['tcp', 'udp']),
                'service': random.choice(self.services),
                'flag': 'SF',  # Normal completion
                'duration': np.random.exponential(2.0),
                'src_bytes': int(np.random.lognormal(7, 2)),
                'dst_bytes': int(np.random.lognormal(8, 2)),
                'packet_count': random.randint(1, 20),
                'wrong_fragment': 0,
                'urgent': 0,
                'timestamp': np.random.uniform(0, 1000)
            }
            samples.append(packet)
        
        return samples
    
    def generate_dos_attack(self, n_samples: int) -> List[dict]:
        """Generate DoS attack traffic."""
        samples = []
        attacker_ip = self._random_ip()
        target_ip = self._random_ip()
        
        for _ in range(n_samples):
            packet = {
                'src_ip': attacker_ip,
                'dst_ip': target_ip,
                'src_port': random.randint(1024, 65535),
                'dst_port': random.choice([80, 443]),
                'protocol': random.choice(['tcp', 'icmp']),
                'service': 'http',
                'flag': random.choice(['S0', 'REJ']),
                'duration': np.random.exponential(0.01),  # Very short
                'src_bytes': int(np.random.uniform(0, 100)),
                'dst_bytes': 0,
                'packet_count': random.randint(50, 500),  # High packet count
                'wrong_fragment': random.randint(0, 3),
                'urgent': 0,
                'timestamp': np.random.uniform(0, 1000)
            }
            samples.append(packet)
        
        return samples
    
    def generate_port_scan(self, n_samples: int) -> List[dict]:
        """Generate port scanning attack traffic."""
        samples = []
        attacker_ip = self._random_ip()
        target_ip = self._random_ip()
        
        for i in range(n_samples):
            packet = {
                'src_ip': attacker_ip,
                'dst_ip': target_ip,
                'src_port': random.randint(1024, 65535),
                'dst_port': 1 + i,  # Sequential port scanning
                'protocol': 'tcp',
                'service': 'other',
                'flag': 'S0',  # Connection attempt without completion
                'duration': np.random.exponential(0.05),
                'src_bytes': 40,  # Small SYN packet
                'dst_bytes': 0,
                'packet_count': 1,
                'wrong_fragment': 0,
                'urgent': 0,
                'timestamp': np.random.uniform(0, 1000)
            }
            samples.append(packet)
        
        return samples
    
    def generate_brute_force(self, n_samples: int) -> List[dict]:
        """Generate brute force attack traffic."""
        samples = []
        attacker_ip = self._random_ip()
        target_ip = self._random_ip()
        
        for _ in range(n_samples):
            packet = {
                'src_ip': attacker_ip,
                'dst_ip': target_ip,
                'src_port': random.randint(1024, 65535),
                'dst_port': random.choice([22, 23, 3389]),  # SSH, Telnet, RDP
                'protocol': 'tcp',
                'service': 'ssh',
                'flag': random.choice(['SF', 'REJ']),
                'duration': np.random.exponential(1.0),
                'src_bytes': int(np.random.uniform(100, 500)),
                'dst_bytes': int(np.random.uniform(50, 200)),
                'packet_count': random.randint(5, 15),
                'wrong_fragment': 0,
                'urgent': 0,
                'timestamp': np.random.uniform(0, 1000)
            }
            samples.append(packet)
        
        return samples
    
    def generate_probe_attack(self, n_samples: int) -> List[dict]:
        """Generate network probing attack traffic."""
        samples = []
        attacker_ip = self._random_ip()
        
        for _ in range(n_samples):
            packet = {
                'src_ip': attacker_ip,
                'dst_ip': self._random_ip(),
                'src_port': random.randint(1024, 65535),
                'dst_port': random.randint(1, 1024),
                'protocol': random.choice(['tcp', 'udp', 'icmp']),
                'service': 'other',
                'flag': random.choice(['S0', 'REJ', 'RSTO']),
                'duration': np.random.exponential(0.1),
                'src_bytes': int(np.random.uniform(0, 200)),
                'dst_bytes': int(np.random.uniform(0, 100)),
                'packet_count': random.randint(1, 5),
                'wrong_fragment': random.randint(0, 2),
                'urgent': 0,
                'timestamp': np.random.uniform(0, 1000)
            }
            samples.append(packet)
        
        return samples
    
    def generate_dataset(self, 
                        n_normal: int = 1000,
                        n_dos: int = 200,
                        n_port_scan: int = 200,
                        n_brute_force: int = 150,
                        n_probe: int = 150) -> Tuple[List[dict], List[int]]:
        """
        Generate complete dataset with labels.
        
        Returns:
            Tuple of (packets, labels) where labels are 0 for normal, 1 for attack
        """
        packets = []
        labels = []
        
        # Normal traffic
        normal = self.generate_normal_traffic(n_normal)
        packets.extend(normal)
        labels.extend([0] * len(normal))
        
        # DoS attacks
        dos = self.generate_dos_attack(n_dos)
        packets.extend(dos)
        labels.extend([1] * len(dos))
        
        # Port scans
        port_scan = self.generate_port_scan(n_port_scan)
        packets.extend(port_scan)
        labels.extend([1] * len(port_scan))
        
        # Brute force
        brute_force = self.generate_brute_force(n_brute_force)
        packets.extend(brute_force)
        labels.extend([1] * len(brute_force))
        
        # Probes
        probe = self.generate_probe_attack(n_probe)
        packets.extend(probe)
        labels.extend([1] * len(probe))
        
        # Shuffle data
        combined = list(zip(packets, labels))
        random.shuffle(combined)
        packets, labels = zip(*combined)
        
        return list(packets), list(labels)
    
    def _random_ip(self) -> str:
        """Generate random IP address."""
        return f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 255)}"
    
    def save_dataset(self, packets: List[dict], labels: List[int], filepath: str):
        """Save dataset to CSV file."""
        df = pd.DataFrame(packets)
        df['label'] = labels
        df.to_csv(filepath, index=False)
        print(f"Dataset saved to {filepath}")
    
    def load_dataset(self, filepath: str) -> Tuple[List[dict], List[int]]:
        """Load dataset from CSV file."""
        df = pd.read_csv(filepath)
        labels = df['label'].tolist()
        df = df.drop('label', axis=1)
        packets = df.to_dict('records')
        return packets, labels
