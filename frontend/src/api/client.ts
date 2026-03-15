import axios from 'axios';
import type{ AnalyzeRequest, AnalyzeResponse, StatisticsResponse } from '../types';

// API base URL
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// API functions
export const analyzeText = async (request: AnalyzeRequest): Promise<AnalyzeResponse> => {
  const response = await api.post<AnalyzeResponse>('/api/analyze', request);
  return response.data;
};

export const getStatistics = async (): Promise<StatisticsResponse> => {
  const response = await api.get<StatisticsResponse>('/api/statistics');
  return response.data;
};

export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;