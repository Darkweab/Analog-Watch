"""
FastAPI application for Quantum IDS.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import asyncio
import json
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from detection.intrusion_detector import IntrusionDetector, RealTimeMonitor
from models.qnn_model import QuantumNeuralNetwork
from preprocessing.feature_extractor import FeatureNormalizer

# Initialize FastAPI app
app = FastAPI(
    title="Quantum IDS API",
    description="Quantum Neural Network for Real-Time Network Intrusion Detection",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
detector: Optional[IntrusionDetector] = None
monitor: Optional[RealTimeMonitor] = None
websocket_clients: List[WebSocket] = []


# Pydantic models
class PacketData(BaseModel):
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    protocol: str
    service: Optional[str] = "other"
    flag: Optional[str] = "SF"
    duration: Optional[float] = 0.0
    src_bytes: Optional[int] = 0
    dst_bytes: Optional[int] = 0
    packet_count: Optional[int] = 1
    wrong_fragment: Optional[int] = 0
    urgent: Optional[int] = 0
    timestamp: Optional[float] = None


class DetectionResponse(BaseModel):
    timestamp: str
    packet_info: Dict
    is_intrusion: bool
    confidence: float
    threat_level: str
    attack_type: str
    processing_time_ms: Optional[float] = None


class StatisticsResponse(BaseModel):
    total_packets: int
    intrusions_detected: int
    detection_rate: float
    avg_processing_time_ms: float
    max_processing_time_ms: float
    min_processing_time_ms: float


class ThresholdUpdate(BaseModel):
    threshold: float


# Initialize detector
def initialize_detector():
    """Initialize the intrusion detector with a trained model."""
    global detector, monitor
    
    # Create a simple model for demonstration
    input_dim = 21  # Feature dimension
    qnn = QuantumNeuralNetwork(input_dim=input_dim, num_classes=2)
    qnn.build_model()
    
    # Initialize normalizer with default values
    normalizer = FeatureNormalizer()
    import numpy as np
    normalizer.mean = np.zeros(input_dim)
    normalizer.std = np.ones(input_dim)
    
    # Create detector
    detector = IntrusionDetector(model=qnn, threshold=0.5)
    detector.normalizer = normalizer
    
    # Create monitor
    monitor = RealTimeMonitor(detector)
    
    # Add callback to broadcast alerts via WebSocket
    async def broadcast_alert(alert: Dict):
        await broadcast_to_websockets(alert)
    
    monitor.add_alert_callback(broadcast_alert)


# WebSocket broadcast
async def broadcast_to_websockets(message: Dict):
    """Broadcast message to all connected WebSocket clients."""
    disconnected = []
    for client in websocket_clients:
        try:
            await client.send_json(message)
        except:
            disconnected.append(client)
    
    # Remove disconnected clients
    for client in disconnected:
        if client in websocket_clients:
            websocket_clients.remove(client)


# API Routes
@app.on_event("startup")
async def startup_event():
    """Initialize detector on startup."""
    initialize_detector()


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main dashboard."""
    web_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "web")
    index_path = os.path.join(web_dir, "index.html")
    
    if os.path.exists(index_path):
        return FileResponse(index_path)
    else:
        return HTMLResponse(content="<h1>Quantum IDS API</h1><p>Dashboard not found. API is running.</p>")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "detector_initialized": detector is not None,
        "monitor_running": monitor is not None and monitor.is_running
    }


@app.post("/detect", response_model=DetectionResponse)
async def detect_intrusion(packet: PacketData):
    """
    Detect intrusion in a single packet.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    packet_dict = packet.dict()
    result = detector.detect(packet_dict)
    
    return result


@app.post("/detect/batch", response_model=List[DetectionResponse])
async def detect_batch(packets: List[PacketData]):
    """
    Detect intrusions in a batch of packets.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    packet_dicts = [p.dict() for p in packets]
    results = detector.detect_batch(packet_dicts)
    
    return results


@app.get("/alerts", response_model=List[DetectionResponse])
async def get_alerts(count: int = 10):
    """
    Get recent intrusion alerts.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    alerts = detector.get_recent_alerts(count)
    return alerts


@app.get("/statistics", response_model=StatisticsResponse)
async def get_statistics():
    """
    Get detection statistics.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    stats = detector.get_statistics()
    return stats


@app.post("/statistics/reset")
async def reset_statistics():
    """
    Reset detection statistics.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    detector.reset_statistics()
    return {"message": "Statistics reset successfully"}


@app.post("/threshold")
async def update_threshold(threshold_data: ThresholdUpdate):
    """
    Update detection threshold.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    try:
        detector.set_threshold(threshold_data.threshold)
        return {"message": f"Threshold updated to {threshold_data.threshold}"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/threshold")
async def get_threshold():
    """
    Get current detection threshold.
    """
    if detector is None:
        raise HTTPException(status_code=503, detail="Detector not initialized")
    
    return {"threshold": detector.threshold}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates.
    """
    await websocket.accept()
    websocket_clients.append(websocket)
    
    try:
        # Send initial connection message
        await websocket.send_json({
            "type": "connection",
            "message": "Connected to Quantum IDS",
            "timestamp": str(asyncio.get_event_loop().time())
        })
        
        # Keep connection alive and receive packets
        while True:
            data = await websocket.receive_text()
            
            try:
                packet_data = json.loads(data)
                
                # Process packet if monitor is available
                if monitor and detector:
                    packet_dict = packet_data
                    result = detector.detect(packet_dict)
                    
                    # Send result back
                    await websocket.send_json({
                        "type": "detection",
                        "data": result
                    })
                    
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON data"
                })
            except Exception as e:
                await websocket.send_json({
                    "type": "error",
                    "message": str(e)
                })
                
    except WebSocketDisconnect:
        if websocket in websocket_clients:
            websocket_clients.remove(websocket)


@app.post("/monitor/start")
async def start_monitor():
    """
    Start real-time monitoring.
    """
    if monitor is None:
        raise HTTPException(status_code=503, detail="Monitor not initialized")
    
    if not monitor.is_running:
        asyncio.create_task(monitor.start())
        return {"message": "Monitor started"}
    else:
        return {"message": "Monitor already running"}


@app.post("/monitor/stop")
async def stop_monitor():
    """
    Stop real-time monitoring.
    """
    if monitor is None:
        raise HTTPException(status_code=503, detail="Monitor not initialized")
    
    monitor.stop()
    return {"message": "Monitor stopped"}


@app.get("/model/info")
async def get_model_info():
    """
    Get information about the quantum neural network model.
    """
    if detector is None or detector.model is None:
        raise HTTPException(status_code=503, detail="Model not initialized")
    
    return {
        "model_type": "Quantum Neural Network",
        "input_dimension": detector.model.input_dim,
        "num_classes": detector.model.num_classes,
        "architecture": "Hybrid Quantum-Classical",
        "quantum_layers": 2,
        "classical_layers": 1
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
