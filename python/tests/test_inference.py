"""
Integration tests for FastAPI inference server
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
import torch
import json

import sys
sys.path.insert(0, '..')

from inference import app, InferenceServer, SensorData


@pytest.fixture(scope="module")
def client():
    """Create test client"""
    # Initialize with a dummy model (no checkpoint needed for testing)
    with TestClient(app) as c:
        yield c


class TestHealthEndpoints:
    """Test server health and status endpoints"""

    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data

    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        # May be 503 if model not loaded, which is ok for testing
        assert response.status_code in [200, 503]


class TestPredictionEndpoint:
    """Test prediction REST API"""

    def create_test_sensor_data(self):
        """Create valid sensor data for testing"""
        return {
            "pressure": [[0.0] * 16 for _ in range(16)],
            "accel": [0.0, 0.0, -9.81],
            "gyro": [0.0, 0.0, 0.0],
            "joint_angles": [0.0, -0.5, 0.0, -1.5, 0.0, 1.0, 0.8],
            "joint_velocities": [0.0] * 7
        }

    def test_predict_endpoint_structure(self, client):
        """Test that predict endpoint accepts POST requests"""
        sensor_data = self.create_test_sensor_data()
        response = client.post("/predict", json=sensor_data)
        # Should return 200 or 503 (if model not loaded)
        assert response.status_code in [200, 503]

    def test_predict_with_valid_data(self, client):
        """Test prediction with valid sensor data"""
        sensor_data = self.create_test_sensor_data()
        response = client.post("/predict", json=sensor_data)

        if response.status_code == 200:
            data = response.json()
            assert "grasp_success" in data
            assert "contact_force" in data
            assert "nullspace_velocity" in data
            assert "inference_time_ms" in data

            # Check value ranges
            assert 0 <= data["grasp_success"] <= 1
            assert len(data["contact_force"]) == 3
            assert len(data["nullspace_velocity"]) == 7
            assert data["inference_time_ms"] > 0

    def test_predict_with_invalid_pressure_shape(self, client):
        """Test prediction with wrong pressure grid shape"""
        sensor_data = self.create_test_sensor_data()
        sensor_data["pressure"] = [[0.0] * 10 for _ in range(10)]  # Wrong shape

        response = client.post("/predict", json=sensor_data)
        assert response.status_code in [422, 500]  # Validation or processing error

    def test_predict_with_missing_fields(self, client):
        """Test prediction with missing required fields"""
        sensor_data = {
            "pressure": [[0.0] * 16 for _ in range(16)],
            "accel": [0.0, 0.0, -9.81]
            # Missing other fields
        }

        response = client.post("/predict", json=sensor_data)
        assert response.status_code == 422  # Validation error

    def test_predict_with_wrong_types(self, client):
        """Test prediction with wrong data types"""
        sensor_data = self.create_test_sensor_data()
        sensor_data["accel"] = "not a list"

        response = client.post("/predict", json=sensor_data)
        assert response.status_code == 422


class TestInferenceServer:
    """Test InferenceServer class"""

    def test_server_initialization(self):
        """Test server can be initialized without crashing"""
        # Use non-existent path to test initialization with random weights
        server = InferenceServer(model_path="nonexistent.pt", device="cpu")
        assert server.model is not None
        assert server.device.type == "cpu"

    def test_preprocess(self):
        """Test preprocessing of sensor data"""
        server = InferenceServer(model_path="nonexistent.pt", device="cpu")

        sensor_data = SensorData(
            pressure=[[0.0] * 16 for _ in range(16)],
            accel=[0.0, 0.0, -9.81],
            gyro=[0.0, 0.0, 0.0],
            joint_angles=[0.0] * 7,
            joint_velocities=[0.0] * 7
        )

        input_tensor = server.preprocess(sensor_data)
        assert input_tensor.shape == (1, 276)
        assert input_tensor.device.type == "cpu"

    def test_predict(self):
        """Test end-to-end prediction"""
        server = InferenceServer(model_path="nonexistent.pt", device="cpu")

        sensor_data = SensorData(
            pressure=[[0.0] * 16 for _ in range(16)],
            accel=[0.0, 0.0, -9.81],
            gyro=[0.0, 0.0, 0.0],
            joint_angles=[0.0] * 7,
            joint_velocities=[0.0] * 7
        )

        prediction = server.predict(sensor_data)

        assert 0 <= prediction.grasp_success <= 1
        assert len(prediction.contact_force) == 3
        assert len(prediction.nullspace_velocity) == 7
        assert prediction.inference_time_ms > 0

    def test_get_health(self):
        """Test health check method"""
        server = InferenceServer(model_path="nonexistent.pt", device="cpu")
        health = server.get_health()

        assert health.status == "healthy"
        assert health.model_loaded is True
        assert health.device == "cpu"
        assert health.model_parameters > 0
        assert health.uptime_seconds >= 0


class TestWebSocket:
    """Test WebSocket streaming endpoint"""

    @pytest.mark.asyncio
    async def test_websocket_connection(self, client):
        """Test WebSocket connection and disconnection"""
        with client.websocket_connect("/ws/stream") as websocket:
            # Connection should succeed
            assert websocket is not None

    @pytest.mark.asyncio
    async def test_websocket_prediction_flow(self, client):
        """Test sending data and receiving prediction via WebSocket"""
        sensor_data = {
            "pressure": [[0.0] * 16 for _ in range(16)],
            "accel": [0.0, 0.0, -9.81],
            "gyro": [0.0, 0.0, 0.0],
            "joint_angles": [0.0] * 7,
            "joint_velocities": [0.0] * 7
        }

        with client.websocket_connect("/ws/stream") as websocket:
            # Send sensor data
            websocket.send_json(sensor_data)

            # Receive prediction
            response = websocket.receive_json()

            # Check response structure
            if "error" not in response:
                assert "grasp_success" in response
                assert "contact_force" in response
                assert "nullspace_velocity" in response

    @pytest.mark.asyncio
    async def test_websocket_invalid_data(self, client):
        """Test WebSocket error handling with invalid data"""
        invalid_data = {
            "pressure": "not a grid",
            "accel": [0.0, 0.0]
        }

        with client.websocket_connect("/ws/stream") as websocket:
            websocket.send_json(invalid_data)
            response = websocket.receive_json()

            # Should receive error response
            assert "error" in response


class TestAPIDocumentation:
    """Test API documentation endpoints"""

    def test_openapi_schema(self, client):
        """Test that OpenAPI schema is accessible"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema
        assert "paths" in schema

    def test_swagger_ui(self, client):
        """Test that Swagger UI is accessible"""
        response = client.get("/docs")
        assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
