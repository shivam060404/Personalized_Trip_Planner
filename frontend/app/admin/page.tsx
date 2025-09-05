'use client';

import { useState } from 'react';
import { useQuery } from 'react-query';
import { getSystemMetrics, getAgentLogs, getHealthStatus } from '@/lib/api';
import { AgentMetrics, SystemHealth } from '@/types/trip';
import { 
  CpuChipIcon, 
  ClockIcon, 
  CheckCircleIcon, 
  ExclamationTriangleIcon,
  XCircleIcon,
  ArrowPathIcon
} from '@heroicons/react/24/outline';
import LoadingSpinner from '@/components/LoadingSpinner';
import { format } from 'date-fns';

const AdminPage = () => {
  const [activeTab, setActiveTab] = useState<'overview' | 'agents' | 'logs'>('overview');
  const [refreshKey, setRefreshKey] = useState(0);

  const { data: health, isLoading: healthLoading } = useQuery(
    ['system-health', refreshKey],
    getHealthStatus,
    { refetchInterval: 30000 } // Refresh every 30 seconds
  );

  const { data: metrics, isLoading: metricsLoading } = useQuery(
    ['agent-metrics', refreshKey],
    getSystemMetrics,
    { refetchInterval: 60000 } // Refresh every minute
  );

  const { data: logs, isLoading: logsLoading } = useQuery(
    ['agent-logs', refreshKey],
    () => getAgentLogs(50),
    { refetchInterval: 10000 } // Refresh every 10 seconds
  );

  const handleRefresh = () => {
    setRefreshKey(prev => prev + 1);
  };

  const getStatusIcon = (status: string) => {
    switch (status.toLowerCase()) {
      case 'healthy':
      case 'active':
      case 'online':
        return <CheckCircleIcon className="w-5 h-5 text-green-500" />;
      case 'warning':
      case 'degraded':
        return <ExclamationTriangleIcon className="w-5 h-5 text-yellow-500" />;
      case 'error':
      case 'offline':
      case 'failed':
        return <XCircleIcon className="w-5 h-5 text-red-500" />;
      default:
        return <ClockIcon className="w-5 h-5 text-gray-500" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'healthy':
      case 'active':
      case 'online':
        return 'text-green-600 bg-green-50';
      case 'warning':
      case 'degraded':
        return 'text-yellow-600 bg-yellow-50';
      case 'error':
      case 'offline':
      case 'failed':
        return 'text-red-600 bg-red-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">System Administration</h1>
          <p className="text-gray-600">Monitor and manage the AI trip planning system</p>
        </div>
        <button
          onClick={handleRefresh}
          className="btn-outline flex items-center space-x-2"
        >
          <ArrowPathIcon className="w-4 h-4" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Tabs */}
      <div className="mb-6">
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            {[
              { key: 'overview', label: 'System Overview' },
              { key: 'agents', label: 'Agent Metrics' },
              { key: 'logs', label: 'Activity Logs' }
            ].map(tab => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key as any)}
                className={`py-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab.key
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {/* System Overview Tab */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* System Health */}
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">System Health</h2>
            {healthLoading ? (
              <div className="flex items-center justify-center py-8">
                <LoadingSpinner />
              </div>
            ) : health ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {Object.entries(health.components).map(([component, status]) => (
                  <div key={component} className="flex items-center space-x-3 p-3 border border-gray-200 rounded-lg">
                    {getStatusIcon(status)}
                    <div>
                      <div className="font-medium text-gray-900 capitalize">
                        {component.replace('_', ' ')}
                      </div>
                      <div className={`text-sm px-2 py-1 rounded-full ${getStatusColor(status)}`}>
                        {status}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                Unable to load system health
              </div>
            )}
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="card">
              <div className="flex items-center">
                <CpuChipIcon className="w-8 h-8 text-primary-600" />
                <div className="ml-3">
                  <div className="text-2xl font-bold text-gray-900">
                    {metrics?.agents?.length || 0}
                  </div>
                  <div className="text-sm text-gray-600">Active Agents</div>
                </div>
              </div>
            </div>
            <div className="card">
              <div className="flex items-center">
                <CheckCircleIcon className="w-8 h-8 text-green-600" />
                <div className="ml-3">
                  <div className="text-2xl font-bold text-gray-900">
                    {metrics?.total_successful_tasks || 0}
                  </div>
                  <div className="text-sm text-gray-600">Successful Tasks</div>
                </div>
              </div>
            </div>
            <div className="card">
              <div className="flex items-center">
                <ClockIcon className="w-8 h-8 text-blue-600" />
                <div className="ml-3">
                  <div className="text-2xl font-bold text-gray-900">
                    {metrics?.average_response_time ? `${metrics.average_response_time}ms` : 'N/A'}
                  </div>
                  <div className="text-sm text-gray-600">Avg Response Time</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Agent Metrics Tab */}
      {activeTab === 'agents' && (
        <div className="space-y-6">
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Agent Performance</h2>
            {metricsLoading ? (
              <div className="flex items-center justify-center py-8">
                <LoadingSpinner />
              </div>
            ) : metrics?.agents ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Agent
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Tasks
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Success Rate
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Avg Response
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Last Activity
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {metrics.agents.map((agent: AgentMetrics, index: number) => (
                      <tr key={index}>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="font-medium text-gray-900">{agent.agent_name}</div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center space-x-2">
                            {getStatusIcon(agent.status)}
                            <span className={`px-2 py-1 text-xs rounded-full ${getStatusColor(agent.status)}`}>
                              {agent.status}
                            </span>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {agent.total_tasks}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {agent.total_tasks > 0 
                            ? `${Math.round((agent.successful_tasks / agent.total_tasks) * 100)}%`
                            : 'N/A'
                          }
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {agent.average_response_time}ms
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {format(new Date(agent.last_activity), 'MMM d, HH:mm')}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                No agent metrics available
              </div>
            )}
          </div>
        </div>
      )}

      {/* Activity Logs Tab */}
      {activeTab === 'logs' && (
        <div className="space-y-6">
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Recent Activity</h2>
            {logsLoading ? (
              <div className="flex items-center justify-center py-8">
                <LoadingSpinner />
              </div>
            ) : logs && logs.length > 0 ? (
              <div className="space-y-3 max-h-96 overflow-y-auto">
                {logs.map((log: any, index: number) => (
                  <div key={index} className="flex items-start space-x-3 p-3 border border-gray-200 rounded-lg">
                    <div className="flex-shrink-0">
                      {getStatusIcon(log.level || log.status || 'info')}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <div className="font-medium text-gray-900">
                          {log.agent_name || log.source || 'System'}
                        </div>
                        <div className="text-sm text-gray-500">
                          {format(new Date(log.timestamp || log.created_at), 'MMM d, HH:mm:ss')}
                        </div>
                      </div>
                      <div className="text-sm text-gray-600 mt-1">
                        {log.message || log.description || log.action}
                      </div>
                      {log.details && (
                        <div className="text-xs text-gray-500 mt-1 font-mono bg-gray-50 p-2 rounded">
                          {JSON.stringify(log.details, null, 2)}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                No recent activity logs
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminPage;