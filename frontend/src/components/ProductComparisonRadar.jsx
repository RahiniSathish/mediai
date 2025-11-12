/**
 * ProductComparisonRadar - Radar chart for multi-dimensional product comparison (FR-043)
 */
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer, Legend } from 'recharts';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';

export default function ProductComparisonRadar({ data, title = "Product Performance Comparison" }) {
  if (!data || data.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            No comparison data available
          </div>
        </CardContent>
      </Card>
    );
  }

  // Get all unique dimensions from products
  const dimensions = ['Safety', 'Efficacy', 'Tolerability', 'Ease of Use', 'Packaging', 'Market Share'];
  
  // Map dimension names to product data keys
  const dimensionKeyMap = {
    'Safety': 'safety',
    'Efficacy': 'efficacy',
    'Tolerability': 'tolerability',
    'Ease of Use': 'easeOfUse',
    'Packaging': 'packaging',
    'Market Share': 'marketShare',
  };
  
  // Transform data for radar chart - each product becomes a series
  const radarData = dimensions.map((dim) => {
    const point = { dimension: dim };
    data.forEach((product) => {
      const key = dimensionKeyMap[dim];
      point[product.name] = product[key] || 0;
    });
    return point;
  });

  const colors = ['hsl(var(--primary))', 'hsl(var(--chart-2))', 'hsl(var(--chart-3))', 'hsl(var(--chart-4))', 'hsl(var(--chart-5))'];

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width="100%" height={400}>
          <RadarChart data={radarData}>
            <PolarGrid className="stroke-muted" />
            <PolarAngleAxis 
              dataKey="dimension" 
              className="text-muted-foreground"
              style={{ fontSize: '12px' }}
            />
            <PolarRadiusAxis 
              angle={90} 
              domain={[0, 5]} 
              className="text-muted-foreground"
            />
            {data.map((product, index) => (
              <Radar
                key={product.name}
                name={product.name}
                dataKey={product.name}
                stroke={colors[index % colors.length]}
                fill={colors[index % colors.length]}
                fillOpacity={0.3}
              />
            ))}
            <Legend />
          </RadarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

