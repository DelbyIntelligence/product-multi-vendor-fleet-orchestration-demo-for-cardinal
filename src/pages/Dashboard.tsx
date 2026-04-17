import { useState } from 'react';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { TrendingUp, Clock, Cpu, Zap, Activity } from 'lucide-react';

export function Dashboard() {
  const [metrics] = useState({
    activeFleets: 5,
    avgLatency: 18.5,
    throughput: 45,
    accuracy: 87,
    uptime: 99.8,
  });

  // Generate mock time-series data
  const [latencyData] = useState(() =>
    Array.from({ length: 24 }, (_, i) => ({
      time: `${i}:00`,
      latency: 15 + Math.random() * 10,
      throughput: 40 + Math.random() * 20,
    }))
  );

  const [accuracyData] = useState(() =>
    Array.from({ length: 50 }, (_, i) => ({
      epoch: i + 1,
      training: 0.6 + (i / 50) * 0.3 + Math.random() * 0.05,
      validation: 0.55 + (i / 50) * 0.3 + Math.random() * 0.05,
    }))
  );

  const [lossData] = useState(() =>
    Array.from({ length: 50 }, (_, i) => ({
      epoch: i + 1,
      loss: 1.0 - (i / 50) * 0.85 + Math.random() * 0.05,
    }))
  );

  return (
    <div className="pt-24 pb-12 px-4 sm:px-6 lg:px-8 min-h-screen">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-4">Performance Dashboard</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Real-time model performance metrics and training analytics
          </p>
        </div>

        {/* Key Metrics */}
        <div className="grid md:grid-cols-2 lg:grid-cols-5 gap-6 mb-8">
          <MetricCard
            icon={Activity}
            label="Active Fleets"
            value={metrics.activeFleets.toString()}
            color="text-green-600"
          />
          <MetricCard
            icon={Clock}
            label="Avg Latency"
            value={`${metrics.avgLatency}ms`}
            color="text-blue-600"
          />
          <MetricCard
            icon={Cpu}
            label="Throughput"
            value={`${metrics.throughput}/s`}
            color="text-purple-600"
          />
          <MetricCard
            icon={TrendingUp}
            label="Accuracy"
            value={`${metrics.accuracy}%`}
            color="text-cardinal-600"
          />
          <MetricCard
            icon={Zap}
            label="Uptime"
            value={`${metrics.uptime}%`}
            color="text-amber-600"
          />
        </div>

        {/* Charts Grid */}
        <div className="grid lg:grid-cols-2 gap-6 mb-6">
          {/* Inference Latency */}
          <div className="card">
            <h3 className="text-lg font-semibold mb-4">Inference Latency (24h)</h3>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={latencyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis dataKey="time" stroke="#9ca3af" />
                <YAxis stroke="#9ca3af" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid #374151',
                    borderRadius: '8px',
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="latency"
                  stroke="#0ea5e9"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Throughput */}
          <div className="card">
            <h3 className="text-lg font-semibold mb-4">Request Throughput (24h)</h3>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={latencyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis dataKey="time" stroke="#9ca3af" />
                <YAxis stroke="#9ca3af" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid #374151',
                    borderRadius: '8px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="throughput"
                  stroke="#8b5cf6"
                  fill="#8b5cf6"
                  fillOpacity={0.3}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Training Metrics */}
        <div className="grid lg:grid-cols-2 gap-6">
          {/* Training Accuracy */}
          <div className="card">
            <h3 className="text-lg font-semibold mb-4">Training Accuracy Curves</h3>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={accuracyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis dataKey="epoch" stroke="#9ca3af" />
                <YAxis stroke="#9ca3af" domain={[0.5, 1]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid #374151',
                    borderRadius: '8px',
                  }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="training"
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={false}
                  name="Training"
                />
                <Line
                  type="monotone"
                  dataKey="validation"
                  stroke="#ef4444"
                  strokeWidth={2}
                  dot={false}
                  name="Validation"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Training Loss */}
          <div className="card">
            <h3 className="text-lg font-semibold mb-4">Training Loss Curve</h3>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={lossData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis dataKey="epoch" stroke="#9ca3af" />
                <YAxis stroke="#9ca3af" domain={[0, 1.2]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid #374151',
                    borderRadius: '8px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="loss"
                  stroke="#dc2626"
                  fill="#dc2626"
                  fillOpacity={0.3}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Model Information */}
        <div className="card mt-6">
          <h3 className="text-lg font-semibold mb-4">Model Information</h3>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Architecture</p>
              <p className="font-semibold">U-Net Transformer</p>
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Parameters</p>
              <p className="font-mono font-semibold">50,000</p>
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Model Size</p>
              <p className="font-mono font-semibold">200 KB</p>
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Input Dimension</p>
              <p className="font-mono font-semibold">276 features</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

interface MetricCardProps {
  icon: any;
  label: string;
  value: string;
  color: string;
}

function MetricCard({ icon: Icon, label, value, color }: MetricCardProps) {
  return (
    <div className="card">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">{label}</p>
          <p className={`text-2xl font-bold ${color}`}>{value}</p>
        </div>
        <Icon className={`w-8 h-8 ${color} opacity-50`} />
      </div>
    </div>
  );
}
