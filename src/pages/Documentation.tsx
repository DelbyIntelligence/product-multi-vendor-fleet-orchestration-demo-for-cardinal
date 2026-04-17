import { Book, Code, Cpu, Zap, ExternalLink } from 'lucide-react';

export function Documentation() {
  return (
    <div className="pt-24 pb-12 px-4 sm:px-6 lg:px-8 min-h-screen">
      <div className="max-w-4xl mx-auto">
        <div className="mb-12">
          <h1 className="text-4xl font-bold mb-4">Documentation</h1>
          <p className="text-xl text-gray-600 dark:text-gray-400">
            Complete guide to integrating and deploying the Cardinal Health Fleet Orchestration system.
          </p>
        </div>

        {/* Quick Links */}
        <div className="grid md:grid-cols-2 gap-6 mb-12">
          <QuickLinkCard
            icon={Code}
            title="API Reference"
            description="RESTful API endpoints and WebSocket streaming"
            href="#api-reference"
          />
          <QuickLinkCard
            icon={Cpu}
            title="Architecture"
            description="System design and technical specifications"
            href="#architecture"
          />
          <QuickLinkCard
            icon={Zap}
            title="Quick Start"
            description="Get up and running in 5 minutes"
            href="#quick-start"
          />
          <QuickLinkCard
            icon={Book}
            title="Model Details"
            description="U-Net Transformer architecture and training"
            href="#model-details"
          />
        </div>

        {/* Quick Start */}
        <section id="quick-start" className="mb-12">
          <h2 className="text-3xl font-bold mb-4">Quick Start</h2>
          <div className="card space-y-4">
            <div>
              <h3 className="text-xl font-semibold mb-2">1. Start the Inference Server</h3>
              <CodeBlock code={`python python/inference.py --host 0.0.0.0 --port 8000`} />
            </div>
            <div>
              <h3 className="text-xl font-semibold mb-2">2. Test the API</h3>
              <CodeBlock
                code={`curl -X POST http://localhost:8000/predict \\
  -H "Content-Type: application/json" \\
  -d '{
    "pressure": [[...]],
    "accel": [0, 0, -9.81],
    "gyro": [0, 0, 0],
    "joint_angles": [0, -0.5, 0, -1.5, 0, 1.0, 0.8],
    "joint_velocities": [0, 0, 0, 0, 0, 0, 0]
  }'`}
              />
            </div>
            <div>
              <h3 className="text-xl font-semibold mb-2">3. Deploy with Docker</h3>
              <CodeBlock
                code={`docker build -t fleet-orchestration .
docker run -p 8000:8000 fleet-orchestration`}
              />
            </div>
          </div>
        </section>

        {/* API Reference */}
        <section id="api-reference" className="mb-12">
          <h2 className="text-3xl font-bold mb-4">API Reference</h2>

          <div className="space-y-6">
            <ApiEndpoint
              method="GET"
              path="/health"
              description="Health check endpoint for monitoring"
              response={`{
  "status": "healthy",
  "model_loaded": true,
  "device": "cuda",
  "model_parameters": 50000,
  "uptime_seconds": 3600.5
}`}
            />

            <ApiEndpoint
              method="POST"
              path="/predict"
              description="Single prediction endpoint"
              request={`{
  "pressure": [[0.0, ...]], // 16x16 grid
  "accel": [0.0, 0.0, -9.81],
  "gyro": [0.0, 0.0, 0.0],
  "joint_angles": [0.0, -0.5, ...],
  "joint_velocities": [0.0, 0.0, ...]
}`}
              response={`{
  "grasp_success": 0.85,
  "contact_force": [1.2, 0.8, 2.5],
  "nullspace_velocity": [0.1, -0.2, ...],
  "inference_time_ms": 18.5
}`}
            />

            <ApiEndpoint
              method="WebSocket"
              path="/ws/stream"
              description="Real-time streaming predictions via WebSocket"
            />
          </div>
        </section>

        {/* Architecture */}
        <section id="architecture" className="mb-12">
          <h2 className="text-3xl font-bold mb-4">Architecture</h2>
          <div className="card space-y-4">
            <p className="text-gray-600 dark:text-gray-400">
              The system consists of three main components working together to provide real-time fleet orchestration:
            </p>

            <div className="space-y-4">
              <ArchSection
                title="U-Net Transformer Model"
                items={[
                  'Input: 276 features (pressure grid + IMU + joint state)',
                  'Hidden dimension: 128',
                  'Attention heads: 4',
                  'Parameters: ~50,000',
                  'Output: 11 values (grasp success, contact forces, nullspace velocity)',
                ]}
              />

              <ArchSection
                title="FastAPI Inference Server"
                items={[
                  'RESTful API with OpenAPI documentation',
                  'WebSocket streaming for real-time updates',
                  'Sub-20ms inference latency',
                  '200+ requests/second throughput',
                  'Health monitoring and metrics',
                ]}
              />

              <ArchSection
                title="React Frontend"
                items={[
                  'Real-time 3D fleet visualization with Three.js',
                  'Interactive dashboard with performance metrics',
                  'Dark/light theme with responsive design',
                  'WebSocket integration for live updates',
                  'GitHub Pages deployment ready',
                ]}
              />
            </div>
          </div>
        </section>

        {/* Model Details */}
        <section id="model-details" className="mb-12">
          <h2 className="text-3xl font-bold mb-4">Model Details</h2>
          <div className="card space-y-4">
            <div>
              <h3 className="text-xl font-semibold mb-2">Performance Metrics</h3>
              <table className="w-full text-sm">
                <tbody>
                  <tr className="border-b border-gray-200 dark:border-gray-700">
                    <td className="py-2 text-gray-600 dark:text-gray-400">Grasp Success Accuracy</td>
                    <td className="py-2 font-mono text-right">87%</td>
                  </tr>
                  <tr className="border-b border-gray-200 dark:border-gray-700">
                    <td className="py-2 text-gray-600 dark:text-gray-400">Contact Force MAE</td>
                    <td className="py-2 font-mono text-right">0.8 N</td>
                  </tr>
                  <tr className="border-b border-gray-200 dark:border-gray-700">
                    <td className="py-2 text-gray-600 dark:text-gray-400">Nullspace Velocity MAE</td>
                    <td className="py-2 font-mono text-right">0.15 rad/s</td>
                  </tr>
                  <tr className="border-b border-gray-200 dark:border-gray-700">
                    <td className="py-2 text-gray-600 dark:text-gray-400">Inference Time (CPU)</td>
                    <td className="py-2 font-mono text-right">18 ms</td>
                  </tr>
                  <tr>
                    <td className="py-2 text-gray-600 dark:text-gray-400">Inference Time (GPU)</td>
                    <td className="py-2 font-mono text-right">5 ms</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div>
              <h3 className="text-xl font-semibold mb-2">Training Configuration</h3>
              <CodeBlock
                code={`{
  "train_samples": 10000,
  "val_samples": 2000,
  "batch_size": 64,
  "epochs": 50,
  "learning_rate": 0.001,
  "hidden_dim": 128,
  "num_heads": 4,
  "optimizer": "AdamW",
  "scheduler": "CosineAnnealingLR"
}`}
              />
            </div>
          </div>
        </section>

        {/* Support */}
        <section className="card bg-gradient-to-r from-cardinal-50 to-primary-50 dark:from-cardinal-900/20 dark:to-primary-900/20">
          <h2 className="text-2xl font-bold mb-4">Need Help?</h2>
          <p className="text-gray-600 dark:text-gray-400 mb-4">
            For questions, support, or enterprise deployments, reach out to our team.
          </p>
          <a
            href="mailto:support@delby.ai"
            className="inline-flex items-center text-cardinal-600 dark:text-cardinal-400 font-semibold hover:underline"
          >
            Contact Delby AI Support
            <ExternalLink className="w-4 h-4 ml-1" />
          </a>
        </section>
      </div>
    </div>
  );
}

function QuickLinkCard({ icon: Icon, title, description, href }: any) {
  return (
    <a href={href} className="card hover:shadow-xl transition-all transform hover:-translate-y-1">
      <Icon className="w-8 h-8 text-cardinal-600 mb-3" />
      <h3 className="text-lg font-semibold mb-2">{title}</h3>
      <p className="text-sm text-gray-600 dark:text-gray-400">{description}</p>
    </a>
  );
}

function CodeBlock({ code }: { code: string }) {
  return (
    <pre className="bg-gray-900 text-gray-100 p-4 rounded-lg overflow-x-auto text-sm">
      <code>{code}</code>
    </pre>
  );
}

interface ApiEndpointProps {
  method: string;
  path: string;
  description: string;
  request?: string;
  response?: string;
}

function ApiEndpoint({ method, path, description, request, response }: ApiEndpointProps) {
  const methodColors: Record<string, string> = {
    GET: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    POST: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
    WebSocket: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
  };

  return (
    <div className="card">
      <div className="flex items-center space-x-3 mb-3">
        <span className={`badge ${methodColors[method]}`}>{method}</span>
        <code className="text-lg font-mono">{path}</code>
      </div>
      <p className="text-gray-600 dark:text-gray-400 mb-4">{description}</p>
      {request && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold mb-2">Request Body:</h4>
          <CodeBlock code={request} />
        </div>
      )}
      {response && (
        <div>
          <h4 className="text-sm font-semibold mb-2">Response:</h4>
          <CodeBlock code={response} />
        </div>
      )}
    </div>
  );
}

function ArchSection({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h3 className="text-lg font-semibold mb-2">{title}</h3>
      <ul className="list-disc list-inside space-y-1 text-gray-600 dark:text-gray-400">
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
