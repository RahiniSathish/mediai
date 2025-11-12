/**
 * Dashboard - Main dashboard page with shadcn/ui components
 */
import { useState, useEffect } from 'react';
import LiveMetricCard from '../components/LiveMetricCard';
import FiltersPanel from '../components/FiltersPanel';
import TimeSeriesChart from '../components/TimeSeriesChart';
import HeatMapChart from '../components/HeatMapChart';
import ComparativeView from '../components/ComparativeView';
import CriticalAlerts from '../components/CriticalAlerts';
import ActiveInsightsList from '../components/ActiveInsightsList';
import TeamActivityFeed from '../components/TeamActivityFeed';
import ExportButton from '../components/ExportButton';
import ProductComparisonRadar from '../components/ProductComparisonRadar';
import IntentDistributionChart from '../components/IntentDistributionChart';
import { getDashboardMetrics, getTrends, getGeographicPatterns, getProductComparison, getIntentDistribution } from '../utils/api';
import { useLiveData } from '../hooks/useLiveData';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Alert, AlertDescription, AlertTitle } from '../components/ui/alert';
import { AlertCircle, Activity } from 'lucide-react';

export default function Dashboard() {
  const [filters, setFilters] = useState({ product: '', country: '', days: 90 });
  const [metrics, setMetrics] = useState(null);
  const [trends, setTrends] = useState(null);
  const [geographicData, setGeographicData] = useState(null);
  const [productComparison, setProductComparison] = useState(null);
  const [intentDistribution, setIntentDistribution] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Live data hook for real-time updates
  const [liveMetrics] = useLiveData('dashboard_metrics');

  // Fetch initial data
  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        setError(null);
        const [metricsData, trendsData, geoData, productData, intentData] = await Promise.all([
          getDashboardMetrics(),
          getTrends(filters),
          getGeographicPatterns(),
          getProductComparison(),
          getIntentDistribution(),
        ]);
        setMetrics(metricsData);
        setTrends(trendsData);
        setGeographicData(geoData);
        setProductComparison(productData);
        setIntentDistribution(intentData);
      } catch (err) {
        console.error('Error fetching dashboard data:', err);
        setError('Failed to load dashboard data. Make sure the backend is running on http://localhost:8000');
        // Set default values so UI can still render
        setMetrics({
          insights_total: 0,
          insights_pending: 0,
          system_metrics: {},
          timestamp: new Date().toISOString(),
          llm_provider: 'Not available',
        });
        setTrends({
          trend: 'no_data',
          change_percentage: 0,
          data_points: {},
        });
        setGeographicData({
          countries: [],
          total_countries: 0,
        });
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [filters]);

  // Update metrics when live data arrives
  useEffect(() => {
    if (liveMetrics) {
      setMetrics((prev) => ({ ...prev, ...liveMetrics }));
    }
  }, [liveMetrics]);

  // Format trend data for chart
  const formatTrendData = () => {
    if (!trends || !trends.data_points) return [];
    
    return Object.entries(trends.data_points).map(([date, count]) => ({
      date,
      value: count,
    }));
  };

  if (loading && !metrics) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
          <p className="mt-4 text-muted-foreground">Loading dashboard...</p>
          <p className="mt-2 text-sm text-muted-foreground">If this takes too long, check if the backend is running</p>
        </div>
      </div>
    );
  }

  // Show dashboard even if metrics is null (will use defaults)
  const displayMetrics = metrics || {
    insights_total: 0,
    insights_pending: 0,
    system_metrics: {},
    timestamp: new Date().toISOString(),
    llm_provider: 'Not available',
  };

  return (
    <div className="p-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="space-y-2 flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold tracking-tight">Dashboard</h1>
            <p className="text-muted-foreground">
              Real-time analytics and insights for medical inquiries
            </p>
          </div>
          <ExportButton filters={filters} />
        </div>

        {/* Error Alert */}
        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertTitle>Connection Error</AlertTitle>
            <AlertDescription>
              {error}
              <br />
              <code className="mt-2 inline-block bg-muted px-2 py-1 rounded text-sm">
                python scripts/server/run_backend.py
              </code>
            </AlertDescription>
          </Alert>
        )}

        {/* Filters */}
        <FiltersPanel filters={filters} onFilterChange={setFilters} />

        {/* Critical Alerts & Active Insights Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <CriticalAlerts />
          <ActiveInsightsList />
        </div>

        {/* Live Metrics Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <LiveMetricCard
            metric="inquiry_volume"
            title="Inquiry Volume"
            initialValue={displayMetrics?.insights_total || 0}
          />
          <LiveMetricCard
            metric="pending_review"
            title="Pending Review"
            initialValue={displayMetrics?.insights_pending || 0}
          />
          <LiveMetricCard
            metric="safety_signals"
            title="Safety Signals"
            initialValue={displayMetrics?.safety_signals || 0}
          />
          <LiveMetricCard
            metric="trend_change"
            title="Trend Change"
            initialValue={trends?.change_percentage || 0}
          />
        </div>

        {/* Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Time Series Chart */}
          <TimeSeriesChart
            data={formatTrendData()}
            title="Inquiry Trends Over Time"
            dataKey="value"
            dateKey="date"
          />

          {/* Intent Distribution */}
          <IntentDistributionChart
            data={intentDistribution?.distribution || []}
            title="Inquiry Intent Distribution"
          />
        </div>

        {/* Product Comparison Radar */}
        {productComparison?.products && productComparison.products.length > 0 && (
          <ProductComparisonRadar
            data={productComparison.products}
            title="Product Performance Comparison"
          />
        )}

        {/* Comparative View */}
        <ComparativeView
          data={[
            { name: 'Current', value: trends?.change_percentage || 0 },
            { name: 'Previous', value: 0 },
          ]}
          title="Trend Comparison"
          dataKeys={['value']}
          colors={['hsl(var(--primary))']}
        />

        {/* Geographic Heat Map & Team Activity */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <HeatMapChart
              data={geographicData}
              title="Geographic Distribution"
            />
          </div>
          <TeamActivityFeed />
        </div>

        {/* System Status */}
        {displayMetrics?.system_metrics && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-5 w-5" />
                System Status
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <div className="text-sm text-muted-foreground">LLM Provider</div>
                  <div className="text-lg font-semibold">{displayMetrics.llm_provider || 'N/A'}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Total Insights</div>
                  <div className="text-lg font-semibold">{displayMetrics.insights_total || 0}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Pending Review</div>
                  <div className="text-lg font-semibold">{displayMetrics.insights_pending || 0}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Last Updated</div>
                  <div className="text-sm font-semibold">
                    {displayMetrics.timestamp ? new Date(displayMetrics.timestamp).toLocaleTimeString() : 'N/A'}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
