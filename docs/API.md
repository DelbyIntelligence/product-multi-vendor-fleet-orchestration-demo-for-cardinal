# API Documentation

## Base URL

**Development**: `http://localhost:8000`  
**Production**: `https://api.delby.ai`

## Authentication

Currently no authentication required. For production deployment, add API key:

```bash
curl -H "X-API-Key: your-api-key" https://api.delby.ai/predict
```

## Endpoints

### GET `/`

Root endpoint with API information.

**Response**:
```json
{
  "message": "Delby Dexterity Inference API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

---

### GET `/health`

Health check endpoint for monitoring.

**Response** (200 OK):
```json
{
  "status": "healthy",
  "model_loaded": true,
  "device": "cuda",
  "model_parameters": 50000,
  "uptime_seconds": 3600.5
}
```

**Response** (503 Service Unavailable):
```json
{
  "detail": "Model not loaded"
}
```

---

### POST `/predict`

Single prediction endpoint.

**Request Body**:
```json
{
  "pressure": [
    [0.0, 0.0, ...],  // 16 rows
    ...               // 16 rows total
  ],
  "accel": [0.0, 0.0, -9.81],
  "gyro": [0.0, 0.0, 0.0],
  "joint_angles": [0.0, -0.5, 0.0, -1.5, 0.0, 1.0, 0.8],
  "joint_velocities": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
}
```

**Field Descriptions**:

| Field | Type | Shape | Description |
|-------|------|-------|-------------|
| `pressure` | float[][] | 16×16 | Pressure grid in N/cm² |
| `accel` | float[] | 3 | Accelerometer reading (m/s²) |
| `gyro` | float[] | 3 | Gyroscope reading (rad/s) |
| `joint_angles` | float[] | 7 | Joint angles (radians) |
| `joint_velocities` | float[] | 7 | Joint velocities (rad/s) |

**Response** (200 OK):
```json
{
  "grasp_success": 0.85,
  "contact_force": [1.2, 0.8, 2.5],
  "nullspace_velocity": [0.1, -0.2, 0.05, 0.15, -0.1, 0.0, 0.08],
  "inference_time_ms": 18.5
}
```

**Field Descriptions**:

| Field | Type | Description |
|-------|------|-------------|
| `grasp_success` | float | Probability of successful grasp [0, 1] |
| `contact_force` | float[3] | 3D contact force vector (N) |
| `nullspace_velocity` | float[7] | Optimal nullspace velocity (rad/s) |
| `inference_time_ms` | float | Inference latency (milliseconds) |

**Error Responses**:

**422 Unprocessable Entity** (validation error):
```json
{
  "detail": [
    {
      "loc": ["body", "pressure"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

**500 Internal Server Error** (prediction failed):
```json
{
  "detail": "Prediction failed: <error message>"
}
```

---

### WebSocket `/ws/stream`

Real-time streaming predictions via WebSocket.

**Connection**:
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/stream');
```

**Client → Server** (send sensor data):
```json
{
  "pressure": [[...]],
  "accel": [...],
  "gyro": [...],
  "joint_angles": [...],
  "joint_velocities": [...]
}
```

**Server → Client** (receive prediction):
```json
{
  "grasp_success": 0.85,
  "contact_force": [1.2, 0.8, 2.5],
  "nullspace_velocity": [0.1, -0.2, 0.05, 0.15, -0.1, 0.0, 0.08],
  "inference_time_ms": 18.5
}
```

**Error Response**:
```json
{
  "error": "Validation error message",
  "type": "ValidationError"
}
```

**Example Usage**:
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/stream');

ws.onopen = () => {
  console.log('Connected');
  
  // Send sensor data
  ws.send(JSON.stringify({
    pressure: Array(16).fill(Array(16).fill(0.0)),
    accel: [0, 0, -9.81],
    gyro: [0, 0, 0],
    joint_angles: [0, -0.5, 0, -1.5, 0, 1.0, 0.8],
    joint_velocities: [0, 0, 0, 0, 0, 0, 0]
  }));
};

ws.onmessage = (event) => {
  const prediction = JSON.parse(event.data);
  console.log('Grasp success:', prediction.grasp_success);
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('Disconnected');
};
```

---

### GET `/docs`

Interactive Swagger UI documentation.

Access at: `http://localhost:8000/docs`

---

### GET `/openapi.json`

OpenAPI schema in JSON format.

---

## Code Examples

### Python

```python
import requests

# Single prediction
response = requests.post('http://localhost:8000/predict', json={
    'pressure': [[0.0] 