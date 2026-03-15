import { useEffect, useState } from 'react';
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { RefreshCw, Info, Loader2 } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Loader } from '../components/ui/Loader';
import axios from 'axios';

// Cluster colors
const CLUSTER_COLORS = [
  '#3b82f6', // blue
  '#ef4444', // red
  '#22c55e', // green
  '#f59e0b', // amber
  '#8b5cf6', // purple
  '#ec4899', // pink
  '#06b6d4', // cyan
  '#f97316', // orange
  '#14b8a6', // teal
  '#6366f1', // indigo
];

const NOISE_COLOR = '#9ca3af'; // gray for noise points

interface ClusterPoint {
  id: string;
  x: number;
  y: number;
  cluster_id: number;
  text: string;
  severity: string;
  age_group: string;
}

interface ClusterInfo {
  cluster_id: number;
  size: number;
  top_terms: string[];
  severity_distribution: Record<string, number>;
  age_distribution: Record<string, number>;
  is_noise?: boolean;
}

interface ClusterData {
  points: ClusterPoint[];
  clusters: ClusterInfo[];
  total_points: number;
  num_clusters: number;
}

// Custom tooltip for scatter plot
const CustomTooltip = ({ active, payload }: { active?: boolean; payload?: Array<{ payload: ClusterPoint }> }) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    return (
      <div className="bg-white dark:bg-gray-800 p-3 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 max-w-xs">
        <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Cluster {data.cluster_id === -1 ? 'Noise' : data.cluster_id}</p>
        <p className="text-sm text-gray-900 dark:text-gray-100 mb-2">{data.text.slice(0, 150)}...</p>
        <div className="flex gap-2 text-xs">
          <span className={`px-2 py-0.5 rounded-full ${
            data.severity === 'severe' ? 'bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-300' :
            data.severity === 'moderate' ? 'bg-amber-100 dark:bg-amber-900/50 text-amber-700 dark:text-amber-300' :
            data.severity === 'mild' ? 'bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-300' :
            'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
          }`}>
            {data.severity}
          </span>
          <span className="px-2 py-0.5 rounded-full bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300">
            {data.age_group}
          </span>
        </div>
      </div>
    );
  }
  return null;
};

export const Clustering = () => {
  const [data, setData] = useState<ClusterData | null>(null);
  const [loading, setLoading] = useState(true);
  const [computing, setComputing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sampleSize, setSampleSize] = useState(500);
  const [nClusters, setNClusters] = useState(6);
  const [selectedCluster, setSelectedCluster] = useState<number | null>(null);

  // Fetch clusters on mount and when parameters change
  useEffect(() => {
    const fetchClusters = async () => {
      try {
        setLoading(true);
        setError(null);
        
        const params = new URLSearchParams({
          sample_size: sampleSize.toString(),
          n_clusters: nClusters.toString(),
          method: 'kmeans',
          refresh: 'false',
        });
        
        const response = await axios.get<ClusterData>(
          `http://localhost:8000/api/clusters?${params}`
        );
        
        setData(response.data);
      } catch (err) {
        setError('Failed to load clustering data. Make sure the backend is running.');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchClusters();
  }, [sampleSize, nClusters]);

  // Recompute clusters with refresh
  const recompute = async () => {
    setComputing(true);
    setError(null);
    
    try {
      const params = new URLSearchParams({
        sample_size: sampleSize.toString(),
        n_clusters: nClusters.toString(),
        method: 'kmeans',
        refresh: 'true',
      });
      
      const response = await axios.get<ClusterData>(
        `http://localhost:8000/api/clusters?${params}`
      );
      
      setData(response.data);
    } catch (err) {
      setError('Failed to recompute clusters.');
      console.error(err);
    } finally {
      setComputing(false);
    }
  };

  // Filter points by selected cluster
  const filteredPoints = selectedCluster !== null
    ? data?.points.filter(p => p.cluster_id === selectedCluster)
    : data?.points;

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader size="lg" text="Loading clustering visualization..." />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-center">
        <Info className="h-12 w-12 text-red-500 mb-4" />
        <p className="text-red-600 dark:text-red-400 text-lg font-medium">{error}</p>
        <Button onClick={recompute} className="mt-4">
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page title */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Symptom Clustering</h2>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Visualize ADE symptom patterns using embeddings and clustering
          </p>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <label className="text-sm text-gray-600 dark:text-gray-300">Samples:</label>
            <select
              value={sampleSize}
              onChange={(e) => setSampleSize(Number(e.target.value))}
              className="border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white rounded-lg px-3 py-1.5 text-sm"
            >
              <option value={250}>250</option>
              <option value={500}>500</option>
              <option value={1000}>1000</option>
              <option value={2000}>2000</option>
            </select>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-sm text-gray-600 dark:text-gray-300">Clusters:</label>
            <select
              value={nClusters}
              onChange={(e) => setNClusters(Number(e.target.value))}
              className="border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white rounded-lg px-3 py-1.5 text-sm"
            >
              {[4, 5, 6, 7, 8, 10, 12].map(n => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>
          <Button onClick={recompute} disabled={computing}>
            {computing ? (
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4 mr-2" />
            )}
            {computing ? 'Computing...' : 'Recompute'}
          </Button>
        </div>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardContent className="py-4">
            <p className="text-sm text-gray-500 dark:text-gray-400">Total Points</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">{data?.total_points || 0}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-4">
            <p className="text-sm text-gray-500 dark:text-gray-400">Clusters Found</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">{data?.num_clusters || 0}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-4">
            <p className="text-sm text-gray-500 dark:text-gray-400">Selected Cluster</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {selectedCluster !== null ? `Cluster ${selectedCluster}` : 'All'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Scatter plot */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Symptom Embedding Space</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-96">
              {filteredPoints && filteredPoints.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis 
                      type="number" 
                      dataKey="x" 
                      name="PC1" 
                      tick={{ fontSize: 12, fill: '#9ca3af' }}
                      stroke="#9ca3af"
                      label={{ value: 'PC1', position: 'bottom', fontSize: 12, fill: '#9ca3af' }}
                    />
                    <YAxis 
                      type="number" 
                      dataKey="y" 
                      name="PC2" 
                      tick={{ fontSize: 12, fill: '#9ca3af' }}
                      stroke="#9ca3af"
                      label={{ value: 'PC2', angle: -90, position: 'left', fontSize: 12, fill: '#9ca3af' }}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Scatter name="Symptoms" data={filteredPoints}>
                      {filteredPoints.map((point, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={point.cluster_id === -1 
                            ? NOISE_COLOR 
                            : CLUSTER_COLORS[point.cluster_id % CLUSTER_COLORS.length]
                          }
                          opacity={0.7}
                        />
                      ))}
                    </Scatter>
                  </ScatterChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex items-center justify-center h-full text-gray-400">
                  No data to display
                </div>
              )}
            </div>
            
            {/* Color legend */}
            <div className="flex flex-wrap gap-3 mt-4 justify-center">
              {data?.clusters
                .filter(c => !c.is_noise)
                .map((cluster) => (
                  <button
                    key={cluster.cluster_id}
                    onClick={() => setSelectedCluster(
                      selectedCluster === cluster.cluster_id ? null : cluster.cluster_id
                    )}
                    className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm transition-all ${
                      selectedCluster === cluster.cluster_id
                        ? 'ring-2 ring-offset-2 ring-blue-500 dark:ring-offset-gray-900'
                        : 'hover:bg-gray-100 dark:hover:bg-gray-700'
                    }`}
                  >
                    <span
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: CLUSTER_COLORS[cluster.cluster_id % CLUSTER_COLORS.length] }}
                    />
                    <span className="text-gray-700 dark:text-gray-300">Cluster {cluster.cluster_id} ({cluster.size})</span>
                  </button>
                ))}
              {selectedCluster !== null && (
                <button
                  onClick={() => setSelectedCluster(null)}
                  className="text-sm text-blue-600 dark:text-blue-400 hover:underline ml-2"
                >
                  Show all
                </button>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Cluster details */}
        <Card>
          <CardHeader>
            <CardTitle>Cluster Details</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4 max-h-96 overflow-y-auto">
              {data?.clusters
                .filter(c => !c.is_noise)
                .map((cluster) => (
                  <div
                    key={cluster.cluster_id}
                    className={`p-3 rounded-lg border transition-all cursor-pointer ${
                      selectedCluster === cluster.cluster_id
                        ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/30'
                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                    }`}
                    onClick={() => setSelectedCluster(
                      selectedCluster === cluster.cluster_id ? null : cluster.cluster_id
                    )}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span
                          className="w-3 h-3 rounded-full"
                          style={{ backgroundColor: CLUSTER_COLORS[cluster.cluster_id % CLUSTER_COLORS.length] }}
                        />
                        <span className="font-medium text-gray-900 dark:text-white">
                          Cluster {cluster.cluster_id}
                        </span>
                      </div>
                      <span className="text-sm text-gray-500 dark:text-gray-400">{cluster.size} points</span>
                    </div>
                    
                    {/* Top terms */}
                    <div className="mb-2">
                      <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Top Terms:</p>
                      <div className="flex flex-wrap gap-1">
                        {cluster.top_terms.slice(0, 5).map((term, i) => (
                          <span
                            key={i}
                            className="px-2 py-0.5 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded text-xs"
                          >
                            {term}
                          </span>
                        ))}
                      </div>
                    </div>
                    
                    {/* Severity distribution */}
                    <div>
                      <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Severity:</p>
                      <div className="flex flex-wrap gap-1">
                        {Object.entries(cluster.severity_distribution).map(([sev, count]) => (
                          <span
                            key={sev}
                            className={`px-2 py-0.5 rounded text-xs ${
                              sev === 'severe' ? 'bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-300' :
                              sev === 'moderate' ? 'bg-amber-100 dark:bg-amber-900/50 text-amber-700 dark:text-amber-300' :
                              sev === 'mild' ? 'bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-300' :
                              'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
                            }`}
                          >
                            {sev}: {count}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Info box */}
      <Card>
        <CardContent className="py-4">
          <div className="flex items-start gap-3">
            <Info className="h-5 w-5 text-blue-500 mt-0.5" />
            <div className="text-sm text-gray-600 dark:text-gray-300">
              <p className="font-medium text-gray-900 dark:text-white mb-1">How Clustering Works</p>
              <p>
                Each point represents a symptom report. Similar symptoms are grouped together using 
                sentence embeddings (all-MiniLM-L6-v2) and KMeans clustering. The x and y axes 
                show the first two principal components (PCA) of the embedding space.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};