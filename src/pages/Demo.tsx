import { useState, useEffect } from 'react';
import { Play, Pause, RotateCcw, Activity } from 'lucide-react';
import { FleetVisualization } from '../components/FleetVisualization';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { ErrorMessage } from '../components/ErrorMessage';
import { api } from '../lib/api';
import type { Fleet, Prediction, HealthStatus } from '../types';

export function Demo() {
  const [isRunning, setIsRunning] = useState(false);
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Mock fleet data for visualization
  const [fleets] = useState<Fleet[]>([
    { id: '1', name: 'AMR-01', vendor: 'Vendor A', status: 'active', position: { x: 0, y: 0, z: 0 }, battery: 85, currentTask: 'Delivery Route 12' },
    { id: '2', name: 'AMR-02', vendor: 'Vendor A', status: 'idle', position: { x: 5, y: 0, z: 3 }, battery: 92 },
    { id: '3', name: 'AGV-01', vendor: 'Vendor B', status: 'active', position: { x: -4, y: 0, z: -2 }, battery: 67, currentTask: 'Pickup Station 5' },
    { id: '4', name: 'AGV-02', vendor: 'Vendor B', status: 'charging', position: { x: 8, y: 0, z: -5 }, battery: 23 },
    { id: '5', name: 'Robot-01', vendor: 'Vendor C', status: 'active', position: { x: -7, y: 0, z: 4 }, battery: 78, currentTask: 'Inventory Check' },
  ]);

  useEffect(() => {
    checkHealth();
  }, []);

  useEffect(() => {
    let interval: number;
    if (isRunning) {
      interval = window.setInterval(() => {
        runPrediction();
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [isRunning]);

  const checkHealth = async () => {
    const result = await api.getHealth();
    if (result.data) {
      setHealth(result.data);
      setError(null);
    } else {
      setError(result.error || 'Failed to connect to API');
    }
  };

  const runPrediction = async () => {
    setLoading(true);
    const sensorData = api.generateMockSensorData();
    const result = await api.predict(sensorData);

    if (result.data) {
      setPrediction(result.data);
      setError(null);
    } else {
      setError(result.error || 'Prediction failed');
      setIsRunning(false);
    }
    setLoading(false);
  };

  const handleReset = () => {
    setIsRunning(false);
    setPrediction(null);
    setError(null);
  };

  return (
    <div className="pt-24 pb-12 px-4 sm:px-6 lg:px-8 min-h-screen">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-4">Live Fleet Demo</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Real-time multi-vendor fleet orchestration with AI-powered collision avoidance and path planning.
          </p>
        </div>

        {error && (
          <div className="mb-6">
            <ErrorMessage message={error} onRetry={checkHealth} />
          </div>
        )}

        {/* Control Panel */}
        <div className="grid lg:grid-cols-3 gap-6 mb-6">
          <div className="card">
            <h3 className="text-lg font-semibold mb-4 flex items-center">
              <Activity className="w-5 h-5 mr-2 text-cardinal-600" />
              Controls
            </h3>
            <div className="space-y-3">
              <button
                onClick={() => setIsRunning(!isRunning)}
                className={`w-full ${isRunning ? 'btn-secondary' : 'btn-primary'} flex items-center justify-center`}
                disabled={loading || !!error}
              >
                {isRunning ? (
                  <>
                    <Pause className="w-5 h-5 mr-2" />
                    Pause Simulation
                  </>
                ) : (
                  <>
                    <Play className="w-5 h-5 mr-2" />
                    Start Simulation
                  </>
                )}
              </button>
              <button
                onClick={handleReset}
                className="w-full btn-secondary flex items-center justify-center"
              >
                <RotateCcw className="w-5 h-5 mr-2" />
                Reset
              </button>
            </div>
          </div>

          {/* API Status */}
          <div className="card">
            <h3 className="text-lg font-semibold mb-4">API Status</h3>
            {health ? (
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Status:</span>
                  <span className="badge bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400">
                    {health.status}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Device:</span>
                  <span className="font-mono">{health.device}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Parameters:</span>
                  <span className="font-mono">{health.model_parameters.toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Uptime:</span>
                  <span className="font-mono">{Math.floor(health.uptime_seconds / 60)}m</span>
                </div>
              </div>
            ) : (
              <LoadingSpinner message="Checking API..." size="sm" />
            )}
          </div>

          {/* Prediction Results */}
          <div className="card">
            <h3 className="text-lg font-semibold mb-4">Latest Prediction</h3>
            {loading ? (
              <LoadingSpinner message="Running inference..." size="sm" />
            ) : prediction ? (
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Grasp Success:</span>
                  <span className="font-mono font-semibold text-cardinal-600">
                    {(prediction.grasp_success * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Contact Force:</span>
                  <span className="font-mono">{prediction.contact_force[0].toFixed(2)}N</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Inference Time:</span>
                  <span className="font-mono">{prediction.inference_time_ms.toFixed(1)}ms</span>
                </div>
              </div>
            ) : (
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Start simulation to see predictions
              </p>
            )}
          </div>
        </div>

        {/* 3D Visualization */}
        <div className="card p-0 overflow-hidden">
          <div className="h-[600px]">
            <FleetVisualization fleets={fleets} />
          </div>
        </div>

        {/* Fleet Status Table */}
        <div className="card mt-6">
          <h3 className="text-lg font-semibold mb-4">Fleet Status</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 dark:border-gray-700">
                  <th className="text-left py-3 px-4">Robot ID</th>
                  <th className="text-left py-3 px-4">Vendor</th>
                  <th className="text-left py-3 px-4">Status</th>
                  <th className="text-left py-3 px-4">Battery</th>
                  <th className="text-left py-3 px-4">Current Task</th>
                </tr>
              </thead>
              <tbody>
                {fleets.map((fleet) => (
                  <tr key={fleet.id} className="border-b border-gray-100 dark:border-gray-800">
                    <td className="py-3 px-4 font-mono">{fleet.name}</td>
                    <td className="py-3 px-4">{fleet.vendor}</td>
                    <td className="py-3 px-4">
                      <span className={`badge ${getStatusColor(fleet.status)}`}>
                        {fleet.status}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center space-x-2">
                        <div className="w-24 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${getBatteryColor(fleet.battery)}`}
                            style={{ width: `${fleet.battery}%` }}
                          />
                        </div>
                        <span className="text-xs">{fleet.battery}%</span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-gray-600 dark:text-gray-400">
                      {fleet.currentTask || '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function getStatusColor(status: Fleet['status']) {
  switch (status) {
    case 'active': return 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400';
    case 'idle': return 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-400';
    case 'charging': return 'bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400';
    case 'maintenance': return 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400';
  }
}

function getBatteryColor(battery: number) {
  if (battery > 50) return 'bg-green-500';
  if (battery > 20) return 'bg-amber-500';
  return 'bg-red-500';
}
