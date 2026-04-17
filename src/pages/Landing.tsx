import { Link } from 'react-router-dom';
import { ArrowRight, Zap, Shield, TrendingUp, Network, Clock, Database } from 'lucide-react';

export function Landing() {
  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="pt-32 pb-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <div className="text-center animate-fade-in">
            <div className="inline-flex items-center px-4 py-2 bg-cardinal-100 dark:bg-cardinal-900/30 text-cardinal-700 dark:text-cardinal-400 rounded-full text-sm font-medium mb-8">
              <Zap className="w-4 h-4 mr-2" />
              Multi-Vendor Fleet Orchestration
            </div>

            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold mb-6 leading-tight">
              Unified Fleet Control for
              <span className="gradient-text block mt-2">Cardinal Health</span>
            </h1>

            <p className="text-xl text-gray-600 dark:text-gray-400 mb-12 max-w-3xl mx-auto">
              Real-time orchestration of multi-vendor robotic fleets with intelligent sensor fusion,
              collision avoidance, and predictive behavior modeling powered by AI.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link to="/demo" className="btn-primary">
                Try Live Demo
                <ArrowRight className="w-5 h-5 ml-2 inline" />
              </Link>
              <Link to="/docs" className="btn-secondary">
                View Documentation
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 bg-gray-50 dark:bg-gray-900/50">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Enterprise-Grade Features</h2>
            <p className="text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
              Built for mission-critical healthcare logistics with safety, reliability, and performance at the core.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <div
                key={index}
                className="card hover:shadow-2xl transition-all duration-300 transform hover:-translate-y-1 animate-slide-up"
                style={{ animationDelay: `${index * 100}ms` }}
              >
                <div className="w-12 h-12 bg-gradient-to-br from-cardinal-600 to-primary-600 rounded-lg flex items-center justify-center mb-4">
                  <feature.icon className="w-6 h-6 text-white" />
                </div>
                <h3 className="text-xl font-semibold mb-3">{feature.title}</h3>
                <p className="text-gray-600 dark:text-gray-400">{feature.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Technical Specs */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Technical Specifications</h2>
            <p className="text-gray-600 dark:text-gray-400">
              Production-ready ML infrastructure built on proven technologies
            </p>
          </div>

          <div className="grid md:grid-cols-4 gap-8">
            {specs.map((spec, index) => (
              <div key={index} className="text-center">
                <div className="text-4xl font-bold text-cardinal-600 mb-2">{spec.value}</div>
                <div className="text-sm text-gray-600 dark:text-gray-400">{spec.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 bg-gradient-to-r from-cardinal-600 to-primary-600">
        <div className="max-w-4xl mx-auto text-center text-white">
          <h2 className="text-4xl font-bold mb-6">Ready to Transform Your Fleet Operations?</h2>
          <p className="text-xl mb-8 opacity-90">
            Experience real-time multi-vendor orchestration with our interactive demo.
          </p>
          <Link to="/demo" className="inline-flex items-center px-8 py-4 bg-white text-cardinal-600 font-semibold rounded-lg hover:bg-gray-100 transition-all shadow-lg hover:shadow-xl transform hover:-translate-y-0.5">
            Launch Demo
            <ArrowRight className="w-5 h-5 ml-2" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-4 sm:px-6 lg:px-8 border-t border-gray-200 dark:border-gray-800">
        <div className="max-w-7xl mx-auto text-center">
          <p className="text-gray-600 dark:text-gray-400 mb-2">
            Built with precision by <span className="font-semibold text-cardinal-600">Delby AI</span>
          </p>
          <p className="text-sm text-gray-500 dark:text-gray-500">
            © 2026 Delby AI. Enterprise ML solutions for intelligent automation.
          </p>
        </div>
      </footer>
    </div>
  );
}

const features = [
  {
    icon: Network,
    title: 'Multi-Vendor Integration',
    description: 'Seamlessly orchestrate fleets from different vendors through a unified control plane with standardized APIs.',
  },
  {
    icon: Shield,
    title: 'Collision Avoidance',
    description: 'Real-time sensor fusion and predictive path planning ensures zero collisions in complex warehouse environments.',
  },
  {
    icon: Clock,
    title: 'Sub-20ms Latency',
    description: 'Edge-optimized U-Net Transformer delivers predictions in under 20ms for real-time decision making.',
  },
  {
    icon: TrendingUp,
    title: 'Predictive Analytics',
    description: 'Machine learning models predict maintenance needs, optimize routes, and improve fleet utilization by 40%.',
  },
  {
    icon: Database,
    title: 'Sensor Fusion',
    description: 'Multi-modal data processing combines pressure, IMU, vision, and positional data for robust perception.',
  },
  {
    icon: Zap,
    title: 'Energy Efficient',
    description: 'Optimized inference requires only 50K parameters and 10MB memory, enabling edge deployment.',
  },
];

const specs = [
  { value: '<20ms', label: 'Inference Latency' },
  { value: '50K', label: 'Model Parameters' },
  { value: '87%', label: 'Prediction Accuracy' },
  { value: '200+', label: 'Requests/sec' },
];
