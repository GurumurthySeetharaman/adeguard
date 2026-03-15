import { useState, useCallback } from 'react';
import { Upload, FileText, CheckCircle, XCircle, Clock, Download, Trash2, RefreshCw } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { SeverityBadge } from '../components/ui/SeverityBadge';
import axios from 'axios';
import type { SeverityLevel } from '../types';

interface BatchJob {
  job_id: string;
  filename: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  total_records: number;
  successful?: number;
  failed?: number;
  severity_distribution?: Record<string, number>;
  created_at: string;
  completed_at?: string;
  error?: string;
}

interface BatchResult {
  original_index: number;
  text: string;
  entities_count: number;
  ade_count: number;
  drug_count: number;
  ades: string;
  drugs: string;
  severity: string;
  severity_confidence: number;
  age_group: string;
  status: string;
}

export const BatchUpload = () => {
  const [file, setFile] = useState<File | null>(null);
  const [textColumn, setTextColumn] = useState('SYMPTOM_TEXT');
  const [ageColumn, setAgeColumn] = useState('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const [currentJob, setCurrentJob] = useState<BatchJob | null>(null);
  const [results, setResults] = useState<BatchResult[]>([]);
  const [polling, setPolling] = useState(false);

  // Handle file selection
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      if (!selectedFile.name.endsWith('.csv')) {
        setError('Please select a CSV file');
        return;
      }
      setFile(selectedFile);
      setError(null);
    }
  };

  // Handle file drop
  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      if (!droppedFile.name.endsWith('.csv')) {
        setError('Please select a CSV file');
        return;
      }
      setFile(droppedFile);
      setError(null);
    }
  }, []);

  // Poll job status
  const pollJobStatus = useCallback(async (jobId: string) => {
    setPolling(true);

    const poll = async () => {
      try {
        const response = await axios.get(`http://localhost:8000/api/batch/status/${jobId}`);
        const job = response.data;
        setCurrentJob(job);

        if (job.status === 'completed') {
          setPolling(false);
          // Fetch results
          const resultsResponse = await axios.get(
            `http://localhost:8000/api/batch/results/${jobId}?limit=100`
          );
          setResults(resultsResponse.data.results);
        } else if (job.status === 'failed') {
          setPolling(false);
          setError(job.error || 'Job failed');
        } else {
          // Continue polling
          setTimeout(poll, 2000);
        }
      } catch {
        setPolling(false);
        setError('Failed to get job status');
      }
    };

    poll();
  }, []);

  // Upload file
  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file');
      return;
    }

    setUploading(true);
    setError(null);
    setResults([]);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const params = new URLSearchParams({ text_column: textColumn });
      if (ageColumn) params.append('age_column', ageColumn);

      const response = await axios.post(
        `http://localhost:8000/api/batch/upload?${params}`,
        formData,
        { headers: { 'Content-Type': 'multipart/form-data' } }
      );

      setCurrentJob({
        job_id: response.data.job_id,
        filename: file.name,
        status: 'queued',
        total_records: response.data.total_records,
        created_at: new Date().toISOString()
      });

      // Start polling for status
      pollJobStatus(response.data.job_id);

    } catch (err: unknown) {
      const errorMessage = axios.isAxiosError(err) 
        ? err.response?.data?.detail || 'Upload failed'
        : 'Upload failed';
      setError(errorMessage);
    } finally {
      setUploading(false);
    }
  };

  // Download results
  const handleDownload = async () => {
    if (!currentJob) return;

    try {
      const response = await axios.get(
        `http://localhost:8000/api/batch/download/${currentJob.job_id}`
      );
      
      const blob = new Blob([JSON.stringify(response.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `adeguard_results_${currentJob.job_id}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setError('Failed to download results');
    }
  };

  // Reset form
  const handleReset = () => {
    setFile(null);
    setCurrentJob(null);
    setResults([]);
    setError(null);
    setPolling(false);
  };

  return (
    <div className="space-y-6">
      {/* Page title */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Batch Upload</h2>
        <p className="text-gray-500 dark:text-gray-400 mt-1">Upload CSV files for bulk ADE analysis</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Upload Section */}
        <Card>
          <CardHeader>
            <CardTitle>Upload CSV File</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Drop zone */}
            <div
              onDrop={handleDrop}
              onDragOver={(e) => e.preventDefault()}
              className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                file ? 'border-green-300 dark:border-green-700 bg-green-50 dark:bg-green-900/20' : 'border-gray-300 dark:border-gray-600 hover:border-blue-400 dark:hover:border-blue-500'
              }`}
            >
              {file ? (
                <div className="flex items-center justify-center gap-3">
                  <FileText className="h-8 w-8 text-green-600 dark:text-green-400" />
                  <div className="text-left">
                    <p className="font-medium text-gray-900 dark:text-white">{file.name}</p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {(file.size / 1024).toFixed(1)} KB
                    </p>
                  </div>
                  <button
                    onClick={() => setFile(null)}
                    className="p-1 hover:bg-gray-200 dark:hover:bg-gray-700 rounded"
                  >
                    <XCircle className="h-5 w-5 text-gray-400" />
                  </button>
                </div>
              ) : (
                <>
                  <Upload className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-600 dark:text-gray-300 mb-2">
                    Drag and drop a CSV file here, or click to browse
                  </p>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={handleFileChange}
                    className="hidden"
                    id="file-input"
                  />
                  <label
                    htmlFor="file-input"
                    className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg cursor-pointer hover:bg-blue-700"
                  >
                    Select File
                  </label>
                </>
              )}
            </div>

            {/* Column configuration */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Text Column Name
                </label>
                <input
                  type="text"
                  value={textColumn}
                  onChange={(e) => setTextColumn(e.target.value)}
                  placeholder="SYMPTOM_TEXT"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white rounded-lg text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Age Column (optional)
                </label>
                <input
                  type="text"
                  value={ageColumn}
                  onChange={(e) => setAgeColumn(e.target.value)}
                  placeholder="AGE_YRS"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white rounded-lg text-sm"
                />
              </div>
            </div>

            {/* Error message */}
            {error && (
              <div className="p-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-300 text-sm">
                {error}
              </div>
            )}

            {/* Upload button */}
            <div className="flex gap-3">
              <Button onClick={handleUpload} disabled={!file || uploading || polling}>
                {uploading ? (
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Upload className="h-4 w-4 mr-2" />
                )}
                {uploading ? 'Uploading...' : 'Upload & Analyze'}
              </Button>
              {currentJob && (
                <Button variant="outline" onClick={handleReset}>
                  <Trash2 className="h-4 w-4 mr-2" />
                  Reset
                </Button>
              )}
            </div>

            {/* Info */}
            <div className="text-xs text-gray-500 dark:text-gray-400 space-y-1">
              <p>• Supported format: CSV files (max 10,000 rows)</p>
              <p>• Default text column: SYMPTOM_TEXT</p>
              <p>• Processing time depends on file size</p>
            </div>
          </CardContent>
        </Card>

        {/* Job Status Section */}
        <Card>
          <CardHeader>
            <CardTitle>Processing Status</CardTitle>
          </CardHeader>
          <CardContent>
            {currentJob ? (
              <div className="space-y-4">
                {/* Status indicator */}
                <div className="flex items-center gap-3">
                  {currentJob.status === 'completed' ? (
                    <CheckCircle className="h-8 w-8 text-green-500" />
                  ) : currentJob.status === 'failed' ? (
                    <XCircle className="h-8 w-8 text-red-500" />
                  ) : (
                    <Clock className="h-8 w-8 text-blue-500 animate-pulse" />
                  )}
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white capitalize">
                      {currentJob.status}
                    </p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      Job ID: {currentJob.job_id}
                    </p>
                  </div>
                </div>

                {/* Progress info */}
                <div className="grid grid-cols-2 gap-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Total Records</p>
                    <p className="text-xl font-bold text-gray-900 dark:text-white">{currentJob.total_records}</p>
                  </div>
                  {currentJob.status === 'completed' && (
                    <div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Successful</p>
                      <p className="text-xl font-bold text-green-600 dark:text-green-400">
                        {currentJob.successful}
                      </p>
                    </div>
                  )}
                </div>

                {/* Severity distribution */}
                {currentJob.severity_distribution && (
                  <div>
                    <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      Severity Distribution
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(currentJob.severity_distribution).map(([sev, count]) => (
                        <div key={sev} className="flex items-center gap-2">
                          <SeverityBadge severity={sev as SeverityLevel} size="sm" />
                          <span className="text-sm text-gray-600 dark:text-gray-300">{count}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Download button */}
                {currentJob.status === 'completed' && (
                  <Button onClick={handleDownload} variant="outline" className="w-full">
                    <Download className="h-4 w-4 mr-2" />
                    Download Results (JSON)
                  </Button>
                )}

                {/* Processing indicator */}
                {polling && (
                  <div className="flex items-center justify-center gap-2 text-blue-600 dark:text-blue-400">
                    <RefreshCw className="h-4 w-4 animate-spin" />
                    <span className="text-sm">Processing... Please wait</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center h-48 text-gray-400">
                <FileText className="h-12 w-12 mb-4" />
                <p>Upload a file to see processing status</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Results Table */}
      {results.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Analysis Results (First 100 records)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200 dark:border-gray-700">
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">#</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Text</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Severity</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">ADEs</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Drugs</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Age Group</th>
                  </tr>
                </thead>
                <tbody>
                  {results.map((result, index) => (
                    <tr key={index} className="border-b border-gray-100 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
                      <td className="py-3 px-4 text-gray-400">{result.original_index + 1}</td>
                      <td className="py-3 px-4 text-gray-900 dark:text-gray-100 max-w-xs truncate" title={result.text}>
                        {result.text.slice(0, 100)}...
                      </td>
                      <td className="py-3 px-4">
                        <SeverityBadge severity={result.severity as SeverityLevel} size="sm" />
                      </td>
                      <td className="py-3 px-4 text-gray-600 dark:text-gray-300">
                        {result.ades || '-'}
                      </td>
                      <td className="py-3 px-4 text-gray-600 dark:text-gray-300">
                        {result.drugs || '-'}
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded text-xs capitalize">
                          {result.age_group}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};