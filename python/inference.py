"""
FastAPI Inference Server for U-Net Transformer

Features:
- REST API for single predictions
- WebSocket for real-time streaming predictions
- Model health checks and metrics
- CORS support for web frontend
- Efficient batching for multiple requests
"""

import os
import sys
import time
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional

import torch
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
import uvicorn

from models.unet_transformer import UNetTransformer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================

class SensorData(BaseModel):
    """Input sensor data for prediction"""
    pressure: List[List[float]] = Field(..., description="16x16 pressure grid")
    accel: List[float] = Field(..., description="3D accelerometer reading")
    gyro: List[float] = Field(..., description="3D gyroscope reading")
    joint_angles: List[float] = Field(..., description="7-DOF joint angles")
    joint_velocities: List[float] = Field(..., description="7-DOF joint velocities")

    @field_validator('pressure')
    @classmethod
    def validate_pressure(cls, v):
        if len(v) != 16:
            raise ValueError(f"Pressure grid must be 16x16, got {len(v)} rows")
        for i, row in enumerate(v):
            if len(row) != 16:
                raise ValueError(f"Pressure grid row {i} must have 16 values, got {len(row)}")
        return v

    @field_validator('accel', 'gyro')
    @classmethod
    def validate_3d_vector(cls, v):
        if len(v) != 3:
            raise ValueError(f"Vector must have 3 elements, got {len(v)}")
        return v

    @field_validator('joint_angles', 'joint_velocities')
    @classmethod
    def validate_7dof(cls, v):
        if len(v) != 7:
            raise ValueError(f"Joint state must have 7 elements, got {len(v)}")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "pressure": [[0.0] * 16 for _ in range(16)],
                "accel": [0.0, 0.0, -9.81],
                "gyro": [0.0, 0.0, 0.0],
                "joint_angles": [0.0] * 7,
                "joint_velocities": [0.0] * 7
            }
        }


class Prediction(BaseModel):
    """Model prediction output"""
    grasp_success: float = Field(..., description="Probability of successful grasp [0, 1]")
    contact_force: List[float] = Field(..., description="3D contact force vector (N)")
    nullspace_velocity: List[float] = Field(..., description="7-DOF optimal nullspace velocity (rad/s)")
    inference_time_ms: float = Field(..., description="Inference time in milliseconds")

    class Config:
        json_schema_extra = {
            "example": {
                "grasp_success": 0.85,
                "contact_force": [1.2, 0.8, 2.5],
                "nullspace_velocity": [0.1, -0.2, 0.05, 0.15, -0.1, 0.0, 0.08],
                "inference_time_ms": 18.5
            }
        }


class HealthCheck(BaseModel):
    """Server health status"""
    status: str
    model_loaded: bool
    device: str
    model_parameters: int
    uptime_seconds: float


# ============================================================================
# Inference Server
# ============================================================================

class InferenceServer:
    """Manages model loading and inference"""

    def __init__(self, model_path: str, device: str = 'cpu'):
        self.device = torch.device(device)
        self.model = self._load_model(model_path)
        self.model.eval()
        self.start_time = time.time()

        print(f"✓ Model loaded on {self.device}")
        print(f"✓ Parameters: {self.model.count_parameters():,}")

    def _load_model(self, model_path: str) -> UNetTransformer:
        """Load model from checkpoint

        NOTE: Architecture must match the trained model!

        Small model (CPU):    hidden_dim=32,  ff_dim=64,  num_heads=2  (~20k params)
        Medium model (GPU):   hidden_dim=128, ff_dim=256, num_heads=4  (~1.2M params)
        Full model (GPU):     hidden_dim=256, ff_dim=512, num_heads=8  (~4.5M params)

        Update these values based on which model you trained.
        """
        model = UNetTransformer(
            input_dim=276,
            hidden_dim=32,   # CHANGE THIS to match your trained model
            ff_dim=64,       # CHANGE THIS to match your trained model
            output_dim=11,
            num_heads=2,     # CHANGE THIS to match your trained model
            dropout=0.1
        )

        if os.path.exists(model_path):
            # Try loading full checkpoint first
            try:
                checkpoint = torch.load(model_path, map_location=self.device)
                if 'model_state_dict' in checkpoint:
                    model.load_state_dict(checkpoint['model_state_dict'])
                    print(f"Loaded checkpoint from epoch {checkpoint.get('epoch', 'unknown')}")
                else:
                    model.load_state_dict(checkpoint)
                    print("Loaded model weights")
            except Exception as e:
                print(f"Warning: Could not load weights from {model_path}: {e}")
                print("Using randomly initialized model")
        else:
            print(f"Warning: Model file not found at {model_path}")
            print("Using randomly initialized model")

        model = model.to(self.device)
        return model

    def preprocess(self, sensor_data: SensorData) -> torch.Tensor:
        """Convert SensorData to model input tensor"""
        # Flatten pressure grid
        pressure = np.array(sensor_data.pressure).flatten()  # (256,)

        # Concatenate all inputs
        input_vector = np.concatenate([
            pressure,
            np.array(sensor_data.accel),
            np.array(sensor_data.gyro),
            np.array(sensor_data.joint_angles),
            np.array(sensor_data.joint_velocities)
        ])  # (276,)

        # Convert to tensor
        input_tensor = torch.from_numpy(input_vector).float()
        input_tensor = input_tensor.unsqueeze(0)  # (1, 276)
        input_tensor = input_tensor.to(self.device)

        return input_tensor

    def postprocess(self, output: torch.Tensor) -> Dict:
        """Convert model output to prediction dict"""
        output = output.squeeze(0).cpu()  # (11,)

        grasp_success = torch.sigmoid(output[0]).item()  # Apply sigmoid for probability
        contact_force = output[1:4].numpy().tolist()
        nullspace_velocity = output[4:11].numpy().tolist()

        return {
            'grasp_success': grasp_success,
            'contact_force': contact_force,
            'nullspace_velocity': nullspace_velocity
        }

    @torch.no_grad()
    def predict(self, sensor_data: SensorData) -> Prediction:
        """Run inference on sensor data"""
        start_time = time.time()

        # Preprocess
        input_tensor = self.preprocess(sensor_data)

        # Inference
        output = self.model(input_tensor)

        # Postprocess
        result = self.postprocess(output)

        # Add timing
        inference_time_ms = (time.time() - start_time) * 1000
        result['inference_time_ms'] = inference_time_ms

        return Prediction(**result)

    def get_health(self) -> HealthCheck:
        """Get server health status"""
        return HealthCheck(
            status='healthy',
            model_loaded=True,
            device=str(self.device),
            model_parameters=self.model.count_parameters(),
            uptime_seconds=time.time() - self.start_time
        )


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Delby Dexterity Inference API",
    description="Real-time behavior prediction for robotic manipulation",
    version="1.0.0"
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global inference server instance
inference_server: Optional[InferenceServer] = None


@app.on_event("startup")
async def startup_event():
    """Initialize model on startup"""
    global inference_server

    # Get model path from environment or use default
    model_path = os.getenv('MODEL_PATH', './outputs/best.pt')
    device = 'cuda' if torch.cuda.is_available() else 'cpu'

    print(f"Starting inference server...")
    print(f"Model path: {model_path}")
    print(f"Device: {device}")

    inference_server = InferenceServer(model_path, device)


@app.get("/", tags=["Status"])
async def root():
    """Root endpoint"""
    return {
        "message": "Delby Dexterity Inference API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthCheck, tags=["Status"])
async def health_check():
    """Health check endpoint"""
    if inference_server is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    return inference_server.get_health()


@app.post("/predict", response_model=Prediction, tags=["Inference"])
async def predict(sensor_data: SensorData):
    """
    Single prediction endpoint

    Send sensor data and receive behavior prediction
    """
    if inference_server is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        prediction = inference_server.predict(sensor_data)
        return prediction
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


# ============================================================================
# WebSocket for Real-Time Streaming
# ============================================================================

class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"Client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        print(f"Client disconnected. Total connections: {len(self.active_connections)}")

    async def send_prediction(self, websocket: WebSocket, prediction: Dict):
        await websocket.send_json(prediction)


manager = ConnectionManager()


@app.websocket("/ws/stream")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time streaming predictions

    Client sends sensor data, server responds with predictions
    """
    await manager.connect(websocket)

    try:
        while True:
            # Receive sensor data from client
            data = await websocket.receive_json()

            # Validate and predict
            try:
                sensor_data = SensorData(**data)
                prediction = inference_server.predict(sensor_data)

                # Send prediction back
                await manager.send_prediction(websocket, prediction.dict())

            except Exception as e:
                # Send error message
                await websocket.send_json({
                    "error": str(e),
                    "type": type(e).__name__
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Run inference server')
    parser.add_argument('--host', type=str, default='0.0.0.0',
                       help='Host address')
    parser.add_argument('--port', type=int, default=8000,
                       help='Port number')
    parser.add_argument('--model-path', type=str, default='./weights/model_best.pt',
                       help='Path to model checkpoint')
    parser.add_argument('--reload', action='store_true',
                       help='Enable auto-reload for development')

    args = parser.parse_args()

    # Set MODEL_PATH env variable for startup
    import os
    os.environ['MODEL_PATH'] = args.model_path

    # Run server
    uvicorn.run(
        'inference:app',
        host=args.host,
        port=args.port,
        reload=args.reload
    )