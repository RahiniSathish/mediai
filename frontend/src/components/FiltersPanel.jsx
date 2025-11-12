/**
 * FiltersPanel - Filter controls for dashboard (shadcn/ui)
 */
import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Input } from './ui/input';
import { Select } from './ui/select';
import { Button } from './ui/button';
import { Filter, X } from 'lucide-react';

export default function FiltersPanel({ onFilterChange, filters = {} }) {
  const [localFilters, setLocalFilters] = useState({
    product: filters.product || '',
    country: filters.country || '',
    days: filters.days || 90,
    reporter_type: filters.reporter_type || 'both',
    urgency: filters.urgency || 'all',
    ...filters,
  });

  const handleChange = (key, value) => {
    const newFilters = { ...localFilters, [key]: value };
    setLocalFilters(newFilters);
    if (onFilterChange) {
      onFilterChange(newFilters);
    }
  };

  const handleReset = () => {
    const resetFilters = { 
      product: '', 
      country: '', 
      days: 90,
      reporter_type: 'both',
      urgency: 'all',
    };
    setLocalFilters(resetFilters);
    if (onFilterChange) {
      onFilterChange(resetFilters);
    }
  };

  return (
    <Card className="mb-6">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Filter className="h-5 w-5" />
          Filters
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {/* First Row: Product, Country, Time Period */}
          <div className="flex flex-wrap gap-4 items-end">
            <div className="flex flex-col gap-2 flex-1 min-w-[200px]">
              <label className="text-sm font-medium text-muted-foreground">Product</label>
              <Input
                type="text"
                value={localFilters.product}
                onChange={(e) => handleChange('product', e.target.value)}
                placeholder="All products"
              />
            </div>
            
            <div className="flex flex-col gap-2 flex-1 min-w-[200px]">
              <label className="text-sm font-medium text-muted-foreground">Country</label>
              <Input
                type="text"
                value={localFilters.country}
                onChange={(e) => handleChange('country', e.target.value)}
                placeholder="All countries"
              />
            </div>
            
            <div className="flex flex-col gap-2 min-w-[180px]">
              <label className="text-sm font-medium text-muted-foreground">Time Period</label>
              <Select
                value={localFilters.days}
                onChange={(e) => handleChange('days', parseInt(e.target.value))}
              >
                <option value={30}>Last 30 days</option>
                <option value={60}>Last 60 days</option>
                <option value={90}>Last 90 days</option>
                <option value={180}>Last 6 months</option>
                <option value={365}>Last year</option>
              </Select>
            </div>
          </div>

          {/* Second Row: Reporter Type, Urgency */}
          <div className="flex flex-wrap gap-4 items-end">
            <div className="flex flex-col gap-2 min-w-[200px]">
              <label className="text-sm font-medium text-muted-foreground">Reporter Type</label>
              <Select
                value={localFilters.reporter_type}
                onChange={(e) => handleChange('reporter_type', e.target.value)}
              >
                <option value="both">Both (HCP & Patients)</option>
                <option value="hcp">HCP only</option>
                <option value="patient">Patients only</option>
              </Select>
            </div>

            <div className="flex flex-col gap-2 min-w-[200px]">
              <label className="text-sm font-medium text-muted-foreground">Urgency</label>
              <Select
                value={localFilters.urgency}
                onChange={(e) => handleChange('urgency', e.target.value)}
              >
                <option value="all">All levels</option>
                <option value="medium_high">Medium & High</option>
                <option value="high">High only</option>
                <option value="critical">Critical only</option>
              </Select>
            </div>

            <Button
              variant="outline"
              onClick={handleReset}
              className="gap-2"
            >
              <X className="h-4 w-4" />
              Reset
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
