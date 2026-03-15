import { useState, useEffect, useCallback, useRef } from 'react';

interface ApiStatus {
  isConnected: boolean;
  lastChecked: Date | null;
  latency: number | null;
  error: string | null;
}

export const useApiStatus = (checkInterval = 30000) => {
  const [status, setStatus] = useState<ApiStatus>({
    isConnected: false,
    lastChecked: null,
    latency: null,
    error: null,
  });
  
  const isMounted = useRef(true);

  const checkConnection = useCallback(async () => {
    const startTime = Date.now();
    
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 5000);
      
      const response = await fetch('http://localhost:8000/health', {
        method: 'GET',
        signal: controller.signal,
      });
      
      clearTimeout(timeoutId);
      const latency = Date.now() - startTime;
      
      if (isMounted.current) {
        if (response.ok) {
          setStatus({
            isConnected: true,
            lastChecked: new Date(),
            latency,
            error: null,
          });
        } else {
          setStatus({
            isConnected: false,
            lastChecked: new Date(),
            latency: null,
            error: `Server error: ${response.status}`,
          });
        }
      }
    } catch (err) {
      if (isMounted.current) {
        setStatus({
          isConnected: false,
          lastChecked: new Date(),
          latency: null,
          error: err instanceof Error ? err.message : 'Connection failed',
        });
      }
    }
  }, []);

  useEffect(() => {
    isMounted.current = true;
    
    // Check after a small delay to avoid immediate setState
    const initialCheck = setTimeout(() => {
      checkConnection();
    }, 100);
    
    // Set up interval for periodic checks
    const interval = setInterval(checkConnection, checkInterval);
    
    return () => {
      isMounted.current = false;
      clearTimeout(initialCheck);
      clearInterval(interval);
    };
  }, [checkConnection, checkInterval]);

  return { ...status, refresh: checkConnection };
};