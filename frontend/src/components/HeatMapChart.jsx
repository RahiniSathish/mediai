/**
 * HeatMapChart - Geographic heat map visualization (FR-042) with shadcn/ui
 */
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';

export default function HeatMapChart({ data, title }) {
  if (!data || !data.countries || data.countries.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            No geographic data available
          </div>
        </CardContent>
      </Card>
    );
  }

  const getIntensityVariant = (intensity) => {
    switch (intensity) {
      case 'critical':
        return 'destructive';
      case 'high':
        return 'default';
      case 'medium':
        return 'secondary';
      case 'low':
        return 'outline';
      default:
        return 'outline';
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {data.countries.map((item, index) => (
            <div
              key={index}
              className="rounded-lg border bg-card p-3 text-center transition-transform hover:scale-105 hover:shadow-md"
            >
              <div className="font-semibold text-sm mb-1">{item.country}</div>
              <div className="text-lg font-bold mb-2">{item.count}</div>
              <Badge variant={getIntensityVariant(item.intensity)} className="text-xs">
                {item.intensity}
              </Badge>
            </div>
          ))}
        </div>
        {data.total_countries && (
          <div className="mt-4 text-sm text-muted-foreground text-center">
            Total countries: {data.total_countries}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

