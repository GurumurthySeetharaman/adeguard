import { useApiStatus } from '../hooks/useApiStatus';
import { Activity, AlertCircle, RefreshCw } from 'lucide-react';

export const ApiStatusIndicator = () => {
  const { isConnected, latency, error, refresh } = useApiStatus(30000);

  return (
    <div className="flex items-center gap-2">
      <button
        onClick={refresh}
        className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-colors"
        title="Refresh connection status"
      >
        <RefreshCw className="h-3.5 w-3.5 text-gray-400" />
      </button>
      
      {isConnected ? (
        <div className="flex items-center gap-2 text-sm">
          <Activity className="h-4 w-4 text-green-500" />
          <span className="text-green-600 dark:text-green-400">Connected</span>
          {latency && (
            <span className="text-gray-400 text-xs">({latency}ms)</span>
          )}
        </div>
      ) : (
        <div className="flex items-center gap-2 text-sm">
          <AlertCircle className="h-4 w-4 text-red-500" />
          <span className="text-red-600 dark:text-red-400">Disconnected</span>
          {error && (
            <span className="text-gray-400 text-xs" title={error}>
              (Error)
            </span>
          )}
        </div>
      )}
    </div>
  );
};