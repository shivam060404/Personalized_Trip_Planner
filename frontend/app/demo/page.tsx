'use client';

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { ScrollArea } from '@/components/ui/scroll-area';
import { 
  Play, 
  CheckCircle, 
  XCircle, 
  Clock, 
  AlertTriangle, 
  Users, 
  MapPin, 
  DollarSign,
  Calendar,
  Plane,
  Building,
  Car,
  Activity,
  TrendingUp,
  Shield,
  Zap,
  RefreshCw
} from 'lucide-react';

interface DemoScenario {
  name: string;
  description: string;
  expected_outcome: string;
  estimated_duration: string;
}

interface DemoFlow {
  flow_id: string;
  scenario: string;
  status: string;
  result: any;
  timestamp: string;
}

interface DemoStep {
  step: number;
  action: string;
  details: any;
  timestamp: string;
}

interface DemoStats {
  total_users: number;
  total_trips: number;
  total_bookings: number;
  total_bookings_value: number;
  average_booking_value: number;
  booking_types_distribution: Record<string, number>;
  trip_statuses_distribution: Record<string, number>;
  departments: string[];
  destinations: string[];
}

const DemoPage: React.FC = () => {
  const [scenarios, setScenarios] = useState<Record<string, DemoScenario>>({});
  const [activeFlow, setActiveFlow] = useState<DemoFlow | null>(null);
  const [flowSteps, setFlowSteps] = useState<DemoStep[]>([]);
  const [loading, setLoading] = useState(false);
  const [demoStats, setDemoStats] = useState<DemoStats | null>(null);
  const [selectedScenario, setSelectedScenario] = useState<string>('');
  const [autoApprove, setAutoApprove] = useState(true);
  const [simulateDelays, setSimulateDelays] = useState(true);

  useEffect(() => {
    loadScenarios();
    loadDemoStats();
  }, []);

  const loadScenarios = async () => {
    try {
      const response = await fetch('/api/demo/scenarios');
      const data = await response.json();
      setScenarios(data.scenarios);
      setDemoStats(data.demo_data_stats);
    } catch (error) {
      console.error('Failed to load scenarios:', error);
    }
  };

  const loadDemoStats = async () => {
    try {
      const response = await fetch('/api/demo/data/statistics');
      const data = await response.json();
      setDemoStats(data);
    } catch (error) {
      console.error('Failed to load demo stats:', error);
    }
  };

  const startDemoFlow = async (scenario: string) => {
    setLoading(true);
    setFlowSteps([]);
    
    try {
      const response = await fetch('/api/demo/start-flow', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          scenario,
          auto_approve: autoApprove,
          simulate_delays: simulateDelays
        })
      });
      
      const data = await response.json();
      setActiveFlow(data);
      
      if (data.result && data.result.steps) {
        setFlowSteps(data.result.steps);
      }
      
    } catch (error) {
      console.error('Failed to start demo flow:', error);
    } finally {
      setLoading(false);
    }
  };

  const resetDemoData = async () => {
    try {
      await fetch('/api/demo/data/reset', { method: 'POST' });
      await loadDemoStats();
    } catch (error) {
      console.error('Failed to reset demo data:', error);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'approved':
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'blocked':
      case 'rejected':
        return <XCircle className="h-5 w-5 text-red-500" />;
      case 'pending_approval':
      case 'escalated':
        return <Clock className="h-5 w-5 text-yellow-500" />;
      default:
        return <AlertTriangle className="h-5 w-5 text-blue-500" />;
    }
  };

  const getScenarioIcon = (scenario: string) => {
    switch (scenario) {
      case 'budget_violation':
        return <DollarSign className="h-6 w-6 text-red-500" />;
      case 'approval_workflow':
        return <Users className="h-6 w-6 text-blue-500" />;
      case 'high_risk_booking':
        return <Shield className="h-6 w-6 text-orange-500" />;
      case 'multi_destination':
        return <MapPin className="h-6 w-6 text-green-500" />;
      case 'last_minute_booking':
        return <Zap className="h-6 w-6 text-purple-500" />;
      case 'complete_workflow':
        return <TrendingUp className="h-6 w-6 text-indigo-500" />;
      default:
        return <Activity className="h-6 w-6 text-gray-500" />;
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD'
    }).format(amount);
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString();
  };

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Trip Planner Demo</h1>
          <p className="text-muted-foreground mt-2">
            Interactive demonstration of the complete trip planning workflow with AI agents, 
            budget enforcement, and approval workflows.
          </p>
        </div>
        <Button onClick={resetDemoData} variant="outline">
          <RefreshCw className="h-4 w-4 mr-2" />
          Reset Demo Data
        </Button>
      </div>

      <Tabs defaultValue="scenarios" className="space-y-6">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="scenarios">Demo Scenarios</TabsTrigger>
          <TabsTrigger value="flow">Active Flow</TabsTrigger>
          <TabsTrigger value="data">Demo Data</TabsTrigger>
          <TabsTrigger value="analytics">Analytics</TabsTrigger>
        </TabsList>

        {/* Demo Scenarios Tab */}
        <TabsContent value="scenarios" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {Object.entries(scenarios).map(([key, scenario]) => (
              <Card key={key} className="hover:shadow-lg transition-shadow">
                <CardHeader>
                  <div className="flex items-center space-x-3">
                    {getScenarioIcon(key)}
                    <div>
                      <CardTitle className="text-lg">{scenario.name}</CardTitle>
                      <CardDescription className="text-sm">
                        {scenario.estimated_duration}
                      </CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <p className="text-sm text-muted-foreground">
                    {scenario.description}
                  </p>
                  
                  <div className="space-y-2">
                    <div className="text-xs font-medium text-muted-foreground">
                      Expected Outcome:
                    </div>
                    <Badge variant="outline" className="text-xs">
                      {scenario.expected_outcome}
                    </Badge>
                  </div>
                  
                  <Button 
                    onClick={() => startDemoFlow(key)}
                    disabled={loading}
                    className="w-full"
                  >
                    <Play className="h-4 w-4 mr-2" />
                    {loading ? 'Starting...' : 'Start Demo'}
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Demo Settings */}
          <Card>
            <CardHeader>
              <CardTitle>Demo Settings</CardTitle>
              <CardDescription>
                Configure how the demo flows behave
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center space-x-4">
                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={autoApprove}
                    onChange={(e) => setAutoApprove(e.target.checked)}
                    className="rounded"
                  />
                  <span className="text-sm">Auto-approve requests (for demo purposes)</span>
                </label>
              </div>
              
              <div className="flex items-center space-x-4">
                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={simulateDelays}
                    onChange={(e) => setSimulateDelays(e.target.checked)}
                    className="rounded"
                  />
                  <span className="text-sm">Simulate realistic processing delays</span>
                </label>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Active Flow Tab */}
        <TabsContent value="flow" className="space-y-6">
          {activeFlow ? (
            <div className="space-y-6">
              {/* Flow Header */}
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="flex items-center space-x-3">
                        {getScenarioIcon(activeFlow.scenario)}
                        <span>{scenarios[activeFlow.scenario]?.name || activeFlow.scenario}</span>
                      </CardTitle>
                      <CardDescription>
                        Flow ID: {activeFlow.flow_id}
                      </CardDescription>
                    </div>
                    <div className="flex items-center space-x-2">
                      {getStatusIcon(activeFlow.result?.final_status || activeFlow.status)}
                      <Badge variant={activeFlow.result?.final_status === 'approved' ? 'default' : 'secondary'}>
                        {activeFlow.result?.final_status || activeFlow.status}
                      </Badge>
                    </div>
                  </div>
                </CardHeader>
              </Card>

              {/* Flow Steps */}
              <Card>
                <CardHeader>
                  <CardTitle>Flow Execution Steps</CardTitle>
                  <CardDescription>
                    Real-time view of the workflow execution
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-96">
                    <div className="space-y-4">
                      {flowSteps.map((step, index) => (
                        <div key={index} className="flex space-x-4">
                          <div className="flex-shrink-0">
                            <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                              <span className="text-sm font-medium text-blue-600">
                                {step.step}
                              </span>
                            </div>
                          </div>
                          <div className="flex-1 space-y-2">
                            <div className="flex items-center justify-between">
                              <h4 className="font-medium">{step.action}</h4>
                              <span className="text-xs text-muted-foreground">
                                {formatTimestamp(step.timestamp)}
                              </span>
                            </div>
                            {step.details && (
                              <div className="bg-gray-50 rounded-lg p-3">
                                <pre className="text-xs text-gray-600 whitespace-pre-wrap">
                                  {JSON.stringify(step.details, null, 2)}
                                </pre>
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>

              {/* Flow Results */}
              {activeFlow.result && (
                <Card>
                  <CardHeader>
                    <CardTitle>Flow Results</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="bg-gray-50 rounded-lg p-4">
                      <pre className="text-sm text-gray-600 whitespace-pre-wrap">
                        {JSON.stringify(activeFlow.result, null, 2)}
                      </pre>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          ) : (
            <Card>
              <CardContent className="flex items-center justify-center h-64">
                <div className="text-center space-y-4">
                  <Activity className="h-12 w-12 text-muted-foreground mx-auto" />
                  <div>
                    <h3 className="font-medium">No Active Flow</h3>
                    <p className="text-sm text-muted-foreground">
                      Start a demo scenario to see the workflow execution
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Demo Data Tab */}
        <TabsContent value="data" className="space-y-6">
          {demoStats && (
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Total Users</CardTitle>
                  <Users className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{demoStats.total_users}</div>
                  <p className="text-xs text-muted-foreground">
                    Across {demoStats.departments.length} departments
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Total Trips</CardTitle>
                  <MapPin className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{demoStats.total_trips}</div>
                  <p className="text-xs text-muted-foreground">
                    To {demoStats.destinations.length} destinations
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Total Bookings</CardTitle>
                  <Calendar className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{demoStats.total_bookings}</div>
                  <p className="text-xs text-muted-foreground">
                    {formatCurrency(demoStats.average_booking_value)} avg
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Total Value</CardTitle>
                  <DollarSign className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {formatCurrency(demoStats.total_bookings_value)}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    All bookings combined
                  </p>
                </CardContent>
              </Card>
            </div>
          )}

          {/* Booking Types Distribution */}
          {demoStats && (
            <Card>
              <CardHeader>
                <CardTitle>Booking Types Distribution</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {Object.entries(demoStats.booking_types_distribution).map(([type, count]) => {
                    const percentage = (count / demoStats.total_bookings) * 100;
                    const icon = type === 'flight' ? <Plane className="h-4 w-4" /> :
                                type === 'hotel' ? <Building className="h-4 w-4" /> :
                                type === 'car' ? <Car className="h-4 w-4" /> :
                                <Activity className="h-4 w-4" />;
                    
                    return (
                      <div key={type} className="space-y-2">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center space-x-2">
                            {icon}
                            <span className="capitalize">{type}</span>
                          </div>
                          <span className="text-sm text-muted-foreground">
                            {count} ({percentage.toFixed(1)}%)
                          </span>
                        </div>
                        <Progress value={percentage} className="h-2" />
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Analytics Tab */}
        <TabsContent value="analytics" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            {/* Trip Status Distribution */}
            {demoStats && (
              <Card>
                <CardHeader>
                  <CardTitle>Trip Status Distribution</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {Object.entries(demoStats.trip_statuses_distribution).map(([status, count]) => {
                      const percentage = (count / demoStats.total_trips) * 100;
                      
                      return (
                        <div key={status} className="space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="capitalize">{status.replace('_', ' ')}</span>
                            <span className="text-sm text-muted-foreground">
                              {count} ({percentage.toFixed(1)}%)
                            </span>
                          </div>
                          <Progress value={percentage} className="h-2" />
                        </div>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Departments */}
            {demoStats && (
              <Card>
                <CardHeader>
                  <CardTitle>Departments</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {demoStats.departments.map((dept) => (
                      <Badge key={dept} variant="outline">
                        {dept}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Popular Destinations */}
          {demoStats && (
            <Card>
              <CardHeader>
                <CardTitle>Popular Destinations</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid gap-2 md:grid-cols-3 lg:grid-cols-4">
                  {demoStats.destinations.map((destination) => (
                    <Badge key={destination} variant="outline" className="justify-center">
                      <MapPin className="h-3 w-3 mr-1" />
                      {destination}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default DemoPage;