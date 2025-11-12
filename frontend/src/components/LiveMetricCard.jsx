/**
 * LiveMetricCard - Displays a single metric with live updates (shadcn/ui)
 */
import { useEffect, useState } from 'react';
import { useLiveData } from '../hooks/useLiveData';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Activity } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function LiveMetricCard({ metric, title, initialValue = 0 }) {
  const [data, isConnected] = useLiveData(metric);
  const [value, setValue] = useState(initialValue);
  const [change, setChange] = useState(0);

  useEffect(() => {
    if (data) {
      setValue(data.value || data.count || 0);
      setChange(data.delta_percent || data.delta || data.change || 0);
    }
  }, [data]);

  const isPositive = change >= 0;

  return (
    <Card className="hover:shadow-lg transition-shadow">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground uppercase">
          {title || metric}
        </CardTitle>
        <div className="flex items-center gap-2">
          <div className={cn(
            "w-2 h-2 rounded-full",
            isConnected ? "bg-green-500" : "bg-gray-400"
          )} title={isConnected ? 'Connected' : 'Disconnected'} />
          <Activity className="h-4 w-4 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-3xl font-bold">{value.toLocaleString()}</div>
        <div className="flex items-center gap-1 mt-2">
          <Badge variant={isPositive ? "default" : "destructive"} className="text-xs">
            {isPositive ? '+' : ''}
            {change.toFixed(1)}%
          </Badge>
          <span className="text-xs text-muted-foreground">vs previous</span>
        </div>
      </CardContent>
    </Card>
  );
}
