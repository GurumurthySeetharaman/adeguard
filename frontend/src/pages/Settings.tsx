import { useEffect, useState } from 'react';
import { Server, Brain, RefreshCw, CheckCircle, XCircle } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import axios from 'axios';

export const Settings = () => {
  const [connected, setConnected] = useState<boolean | null>(null);
  const [loading, setLoading] = useState(true);
  const [modelInfo, setModelInfo] = useState<{
    ner: string;
    severity: string;
    embeddings: string;
  } | null>(null);

  const checkConnection = async () => {
    setLoading(true);
    try {
      const response = await axios.get('http://localhost:8000/health');
      setConnected(true);
      setModelInfo({
        ner: `${response.data.models?.ner?.type || 'SciSpacy'} (${response.data.models?.ner?.model_name || 'en_core_sci_sm'})`,
        severity: response.data.models?.severity?.method || 'Rule-based + DistilBERT',
        embeddings: response.data.models?.embeddings?.model_name || 'all-MiniLM-L6-v2',
      });
    } catch {
      setConnected(false);
      setModelInfo(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    checkConnection();
  }, []);

  return (
    <div className="space-y-6">
      {/* Page title */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Settings</h2>
        <p className="text-gray-500 dark:text-gray-400 mt-1">Configure system preferences</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* API Status */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Server className="h-5 w-5 text-gray-400" />
              API Configuration
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300">API Endpoint</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">http://localhost:8000</p>
              </div>
              <div className="flex items-center gap-2">
                {loading ? (
                  <RefreshCw className="h-5 w-5 text-gray-400 animate-spin" />
                ) : connected ? (
                  <>
                    <CheckCircle className="h-5 w-5 text-green-500" />
                    <span className="text-sm text-green-600 dark:text-green-400">Connected</span>
                  </>
                ) : (
                  <>
                    <XCircle className="h-5 w-5 text-red-500" />
                    <span className="text-sm text-red-600 dark:text-red-400">Disconnected</span>
                  </>
                )}
              </div>
            </div>

            <Button variant="outline" onClick={checkConnection} disabled={loading}>
              <RefreshCw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
              Check Connection
            </Button>
          </CardContent>
        </Card>

        {/* Model Information */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Brain className="h-5 w-5 text-gray-400" />
              Model Information
            </CardTitle>
          </CardHeader>
          <CardContent>
            {modelInfo ? (
              <div className="space-y-4">
                <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">NER Model</p>
                  <p className="text-sm text-gray-900 dark:text-white">{modelInfo.ner}</p>
                </div>

                <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Severity Classifier</p>
                  <p className="text-sm text-gray-900 dark:text-white">{modelInfo.severity}</p>
                </div>

                <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Embeddings</p>
                  <p className="text-sm text-gray-900 dark:text-white">{modelInfo.embeddings}</p>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                {loading ? 'Loading...' : 'Unable to fetch model info'}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};