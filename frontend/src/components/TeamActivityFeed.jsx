/**
 * TeamActivityFeed - Displays team activity (FR-037)
 */
import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { User, CheckCircle, FileText, AlertCircle } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

// Mock team activity data - in production, this would come from WebSocket or API
const mockActivities = [
  {
    id: 1,
    user: 'Yvonne',
    action: 'approved',
    target: 'Product X safety insight',
    timestamp: new Date(Date.now() - 5 * 60000), // 5 minutes ago
    type: 'approval',
  },
  {
    id: 2,
    user: 'Jagdeep',
    action: 'exported',
    target: 'Q1 performance report',
    timestamp: new Date(Date.now() - 15 * 60000), // 15 minutes ago
    type: 'export',
  },
  {
    id: 3,
    user: 'System',
    action: 'detected',
    target: 'German market pattern',
    timestamp: new Date(Date.now() - 30 * 60000), // 30 minutes ago
    type: 'detection',
  },
];

export default function TeamActivityFeed() {
  const [activities, setActivities] = useState(mockActivities);

  const getActionIcon = (type) => {
    switch (type) {
      case 'approval':
        return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'export':
        return <FileText className="h-4 w-4 text-blue-600" />;
      case 'detection':
        return <AlertCircle className="h-4 w-4 text-orange-600" />;
      default:
        return <User className="h-4 w-4 text-muted-foreground" />;
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <User className="h-5 w-5" />
          Team Activity
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {activities.map((activity) => (
          <div
            key={activity.id}
            className="flex items-start gap-3 p-2 rounded-lg hover:bg-muted/50 transition-colors"
          >
            <div className="mt-0.5">{getActionIcon(activity.type)}</div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-sm">{activity.user}</span>
                <span className="text-sm text-muted-foreground">
                  {activity.action} {activity.target}
                </span>
              </div>
              <span className="text-xs text-muted-foreground">
                {formatDistanceToNow(activity.timestamp, { addSuffix: true })}
              </span>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}


