import type { SensorData, Prediction, HealthStatus, ApiResponse } from '../types';

const API_BASE_URL = import.meta.env.PROD
  ? 'https://api.delby.ai'
  : '/api';

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options?: RequestInit
  ): Promise<ApiResponse<T>> {
    try {
      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options?.headers,
        },
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
        return {
          error: error.detail || `HTTP ${response.status}`,
          status: response.status,
        };
      }

      const data = await response.json();
      return { data, status: response.status };
    } catch (error) {
      return {
        error: error instanceof Error ? error.message : 'Network error',
        status: 0,
      };
    }
  }

  async getHealth(): Promise<ApiResponse<HealthStatus>> {
    return this.request<HealthStatus>('/health');
  }

  async predict(sensorData: SensorData): Promise<ApiResponse<Prediction>> {
    return this.request<Prediction>('/predict', {
      method: 'POST',
      body: JSON.stringify(sensorData),
    });
  }

  createWebSocket(onMessage: (data: Prediction) => void, onError?: (error: Event) => void): WebSocket | null {
    try {
      const wsUrl = this.baseUrl.replace(/^http/, 'ws') + '/ws/stream';
      const ws = new WebSocket(wsUrl);

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          onMessage(data);
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error);
        }
      };

      ws.onerror = (event) => {
        console.error('WebSocket error:', event);
        onError?.(event);
      };

      return ws;
    } catch (error) {
      console.error('Failed to create WebSocket:', error);
      return null;
    }
  }

  // Generate mock sensor data for demo
  generateMockSensorData(): SensorData {
    return {
      pressure: Array(16).fill(0).map(() =>
        Array(16).fill(0).map(() => Math.random() * 0.5)
      ),
      accel: [Math.random() - 0.5, Math.random() - 0.5, -9.81],
      gyro: [Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5],
      joint_angles: Array(7).fill(0).map(() => (Math.random() - 0.5) * Math.PI),
      joint_velocities: Array(7).fill(0).map(() => (Math.random() - 0.5) * 0.5),
    };
  }
}

export const api = new ApiClient();
