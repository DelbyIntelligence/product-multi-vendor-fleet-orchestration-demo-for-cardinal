export interface SensorData {
  pressure: number[][];
  accel: [number, number, number];
  gyro: [number, number, number];
  joint_angles: number[];
  joint_velocities: number[];
}

export interface Prediction {
  grasp_success: number;
  contact_force: [number, number, number];
  nullspace_velocity: number[];
  inference_time_ms: number;
}

export interface ApiResponse<T> {
  data?: T;
  error?: string;
  status: number;
}

export interface HealthStatus {
  status: 'healthy' | 'unhealthy';
  model_loaded: boolean;
  device: string;
  model_parameters: number;
  uptime_seconds: number;
}

export interface Fleet {
  id: string;
  name: string;
  vendor: string;
  status: 'active' | 'idle' | 'charging' | 'maintenance';
  position: { x: number; y: number; z: number };
  battery: number;
  currentTask?: string;
}

export interface Metric {
  timestamp: number;
  value: number;
  label: string;
}

export type Theme = 'light' | 'dark';
