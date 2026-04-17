import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from './hooks/useTheme';
import { Navigation } from './components/Navigation';
import { Landing } from './pages/Landing';
import { Demo } from './pages/Demo';
import { Dashboard } from './pages/Dashboard';
import { Documentation } from './pages/Documentation';

function App() {
  const basename = import.meta.env.PROD
    ? '/demo-multi-vendor-fleet-orchestration-demo-fo'
    : '/';

  return (
    <ThemeProvider>
      <Router basename={basename}>
        <div className="min-h-screen bg-white dark:bg-gray-900 transition-colors duration-200">
          <Navigation />
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/demo" element={<Demo />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/docs" element={<Documentation />} />
          </Routes>
        </div>
      </Router>
    </ThemeProvider>
  );
}

export default App;
