import { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Activity, AlertTriangle, Users, Pill, TrendingUp, Clock } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Loader } from '../components/ui/Loader';
import { getStatistics } from '../api/client';
import type { StatisticsResponse } from '../types';

const SEVERITY_COLORS = {
  mild: '#22c55e',
  moderate: '#f59e0b',
  severe: '#ef4444',
  unknown: '#6b7280',
};

export const Dashboard = () => {
  const [stats, setStats] = useState<StatisticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await getStatistics();
        setStats(data);
      } catch (err) {
        setError('Failed to load statistics. Make sure the backend is running.');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader size="lg" text="Loading dashboard..." />
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-center">
        <AlertTriangle className="h-12 w-12 text-red-500 mb-4" />
        <p className="text-red-600 dark:text-red-400 text-lg font-medium">{error || 'Failed to load data'}</p>
        <p className="text-gray-500 dark:text-gray-400 mt-2">Please check if the backend server is running on port 8000</p>
      </div>
    );
  }

  // Prepare chart data
  const severityData = [
    { name: 'Mild', value: stats.severity_distribution.mild, color: SEVERITY_COLORS.mild },
    { name: 'Moderate', value: stats.severity_distribution.moderate, color: SEVERITY_COLORS.moderate },
    { name: 'Severe', value: stats.severity_distribution.severe, color: SEVERITY_COLORS.severe },
    { name: 'Unknown', value: stats.severity_distribution.unknown, color: SEVERITY_COLORS.unknown },
  ];

  const topAdesData = stats.top_ades.slice(0, 6).map(ade => ({
    name: ade.name.charAt(0).toUpperCase() + ade.name.slice(1),
    count: ade.count,
  }));

  const ageData = [
    { name: 'Infant', value: stats.age_distribution.infant, color: '#8b5cf6' },
    { name: 'Child', value: stats.age_distribution.child, color: '#a78bfa' },
    { name: 'Adolescent', value: stats.age_distribution.adolescent, color: '#c4b5fd' },
    { name: 'Adult', value: stats.age_distribution.adult, color: '#3b82f6' },
    { name: 'Elderly', value: stats.age_distribution.elderly, color: '#60a5fa' },
  ];

  // Calculate percentages
  const totalSeverity = Object.values(stats.severity_distribution).reduce((a, b) => a + b, 0);
  const severePercentage = ((stats.severity_distribution.severe / totalSeverity) * 100).toFixed(1);

  return (
    <div className="space-y-6">
      {/* Page title */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h2>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Overview of adverse drug event analysis from VAERS data</p>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
          <Clock className="h-4 w-4" />
          <span>Last updated: {new Date(stats.last_updated).toLocaleString()}</span>
        </div>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="p-3 bg-blue-100 dark:bg-blue-900/50 rounded-xl">
              <Activity className="h-6 w-6 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">Total Records</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">{stats.total_records.toLocaleString()}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="p-3 bg-red-100 dark:bg-red-900/50 rounded-xl">
              <AlertTriangle className="h-6 w-6 text-red-600 dark:text-red-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">Severe Cases</p>
              <div className="flex items-baseline gap-2">
                <p className="text-2xl font-bold text-gray-900 dark:text-white">{stats.severity_distribution.severe.toLocaleString()}</p>
                <span className="text-sm text-red-600 dark:text-red-400">({severePercentage}%)</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="p-3 bg-green-100 dark:bg-green-900/50 rounded-xl">
              <Users className="h-6 w-6 text-green-600 dark:text-green-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">Adult Patients</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">{stats.age_distribution.adult.toLocaleString()}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="p-3 bg-purple-100 dark:bg-purple-900/50 rounded-xl">
              <Pill className="h-6 w-6 text-purple-600 dark:text-purple-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">Top Drug</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white truncate">{stats.top_drugs[0]?.name || 'N/A'}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Severity Distribution Pie Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-gray-400" />
              Severity Distribution
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={severityData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, percent }) => `${name} ${((percent ?? 0) * 100).toFixed(0)}%`}
                    labelLine={true}
                  >
                    {severityData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            {/* Legend */}
            <div className="flex justify-center gap-6 mt-4">
              {severityData.map((entry, index) => (
                <div key={index} className="flex items-center gap-2">
                  <span 
                    className="w-3 h-3 rounded-full" 
                    style={{ backgroundColor: entry.color }}
                  ></span>
                  <span className="text-sm text-gray-600 dark:text-gray-300">{entry.name}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Top ADEs Bar Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-gray-400" />
              Top Adverse Events
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topAdesData} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="#374151" />
                  <XAxis type="number" tickFormatter={(value) => value.toLocaleString()} stroke="#9ca3af" />
                  <YAxis 
                    dataKey="name" 
                    type="category" 
                    width={100} 
                    tick={{ fontSize: 12, fill: '#9ca3af' }}
                    stroke="#9ca3af"
                  />
                  <Tooltip 
                    contentStyle={{ 
                      backgroundColor: 'rgb(31, 41, 55)', 
                      border: 'none', 
                      borderRadius: '8px',
                      color: '#fff'
                    }} 
                  />
                  <Bar 
                    dataKey="count" 
                    fill="#3b82f6" 
                    radius={[0, 4, 4, 0]}
                    maxBarSize={30}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Age Distribution */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-gray-400" />
              Age Distribution
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={ageData}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#374151" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#9ca3af' }} stroke="#9ca3af" />
                  <YAxis tickFormatter={(value) => value.toLocaleString()} stroke="#9ca3af" tick={{ fill: '#9ca3af' }} />
                  <Tooltip 
                    contentStyle={{ 
                      backgroundColor: 'rgb(31, 41, 55)', 
                      border: 'none', 
                      borderRadius: '8px',
                      color: '#fff'
                    }} 
                  />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={50}>
                    {ageData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Top Drugs Table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Pill className="h-5 w-5 text-gray-400" />
              Top Drugs/Vaccines Reported
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-200 dark:border-gray-700">
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Rank</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Drug/Vaccine</th>
                    <th className="text-right py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">Reports</th>
                    <th className="text-right py-3 px-4 text-sm font-medium text-gray-500 dark:text-gray-400">%</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.top_drugs.slice(0, 5).map((drug, index) => (
                    <tr key={index} className="border-b border-gray-100 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
                      <td className="py-3 px-4 text-sm text-gray-400">{index + 1}</td>
                      <td className="py-3 px-4 text-sm font-medium text-gray-900 dark:text-white">{drug.name}</td>
                      <td className="py-3 px-4 text-sm text-gray-600 dark:text-gray-300 text-right">{drug.count.toLocaleString()}</td>
                      <td className="py-3 px-4 text-sm text-right">
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-blue-100 dark:bg-blue-900/50 text-blue-800 dark:text-blue-300 text-xs font-medium">
                          {drug.percentage}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Stats Summary */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Summary</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="text-center p-4 bg-green-50 dark:bg-green-900/30 rounded-lg">
              <p className="text-2xl font-bold text-green-600 dark:text-green-400">{stats.severity_distribution.mild.toLocaleString()}</p>
              <p className="text-sm text-gray-600 dark:text-gray-300">Mild Cases</p>
            </div>
            <div className="text-center p-4 bg-amber-50 dark:bg-amber-900/30 rounded-lg">
              <p className="text-2xl font-bold text-amber-600 dark:text-amber-400">{stats.severity_distribution.moderate.toLocaleString()}</p>
              <p className="text-sm text-gray-600 dark:text-gray-300">Moderate Cases</p>
            </div>
            <div className="text-center p-4 bg-red-50 dark:bg-red-900/30 rounded-lg">
              <p className="text-2xl font-bold text-red-600 dark:text-red-400">{stats.severity_distribution.severe.toLocaleString()}</p>
              <p className="text-sm text-gray-600 dark:text-gray-300">Severe Cases</p>
            </div>
            <div className="text-center p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <p className="text-2xl font-bold text-gray-600 dark:text-gray-300">{stats.severity_distribution.unknown.toLocaleString()}</p>
              <p className="text-sm text-gray-600 dark:text-gray-300">Unknown</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};