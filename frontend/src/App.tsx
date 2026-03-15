import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { Analyze } from './pages/Analyze';
import { Statistics } from './pages/Statistics';
import { Clustering } from './pages/Clustering';
import { BatchUpload } from './pages/BatchUpload';
import { Settings } from './pages/Settings';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider, useToast } from './context/ToastContext';
import { ToastContainer } from './components/ui/Toast';

const queryClient = new QueryClient();

const ToastWrapper = () => {
  const { toasts, removeToast } = useToast();
  return <ToastContainer toasts={toasts} removeToast={removeToast} />;
};

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<Layout />}>
                <Route index element={<Dashboard />} />
                <Route path="analyze" element={<Analyze />} />
                <Route path="statistics" element={<Statistics />} />
                <Route path="clustering" element={<Clustering />} />
                <Route path="batch" element={<BatchUpload />} />
                <Route path="settings" element={<Settings />} />
              </Route>
            </Routes>
          </BrowserRouter>
          <ToastWrapper />
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;