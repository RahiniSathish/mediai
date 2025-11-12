/**
 * ActiveInsightsList - Displays active insights with confidence scores (FR-037)
 */
import { useEffect, useState } from 'react';
import { useLiveData } from '../hooks/useLiveData';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function ActiveInsightsList() {
  const [insightsData] = useLiveData('active_insights');
  const [insights, setInsights] = useState([]);

  useEffect(() => {
    if (insightsData?.insights) {
      setInsights(insightsData.insights);
    }
  }, [insightsData]);

  const getTrendIcon = (trend) => {
    switch (trend?.toLowerCase()) {
      case 'increasing':
        return <TrendingUp className="h-4 w-4 text-destructive" />;
      case 'decreasing':
        return <TrendingDown className="h-4 w-4 text-green-600" />;
      default:
        return <Minus className="h-4 w-4 text-muted-foreground" />;
    }
  };

  const getTrendColor = (trend) => {
    switch (trend?.toLowerCase()) {
      case 'increasing':
        return 'text-destructive';
      case 'decreasing':
        return 'text-green-600';
      default:
        return 'text-muted-foreground';
    }
  };

  if (!insights || insights.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Active Insights</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">No active insights at this time</p>
        </CardContent>
      </Card>
    );
  }

  // Calculate average confidence
  const avgConfidence = insights.reduce((sum, i) => sum + (i.confidence || 0), 0) / insights.length;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>Active Insights</span>
          <Badge variant="outline" className="text-xs">
            Avg Confidence: {(avgConfidence * 100).toFixed(0)}%
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {insights.map((insight) => (
          <div
            key={insight.id}
            className="border rounded-lg p-3 hover:shadow-md transition-shadow cursor-pointer"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <h4 className="font-semibold text-sm">{insight.title}</h4>
                  <Badge variant="outline" className="text-xs">
                    {insight.category}
                  </Badge>
                </div>
                <div className="flex items-center gap-3 mt-2">
                  {getTrendIcon(insight.trend)}
                  <span className={cn("text-xs font-medium", getTrendColor(insight.trend))}>
                    {insight.trend === 'increasing' && '↑'}
                    {insight.trend === 'decreasing' && '↓'}
                    {insight.change_percentage !== undefined && insight.change_percentage !== 0
                      ? `${Math.abs(insight.change_percentage).toFixed(0)}%`
                      : 'Stable'}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    Confidence: {(insight.confidence * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}


