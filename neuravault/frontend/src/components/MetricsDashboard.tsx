'use client';

import React, { useEffect, useState } from 'react';
import { TrendingUp, Search, MousePointer, Clock, AlertCircle } from 'lucide-react';
import { logger } from '@/lib/logger';

interface SearchMetrics {
  total_searches: number;
  searches_with_clicks: number;
  ctr: number;
  mrr: number;
  precision_at_3: number;
  precision_at_5: number;
  avg_dwell_time: number;
  period_days: number;
}

interface MetricsDashboardProps {
  vaultId: string;
  timeWindowHours?: number;
}

export function MetricsDashboard({ vaultId, timeWindowHours = 24 }: MetricsDashboardProps) {
  const [metrics, setMetrics] = useState<SearchMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchMetrics();
  }, [vaultId, timeWindowHours]);

  const fetchMetrics = async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(
        `/api/v1/metrics/search/${vaultId}?time_window_hours=${timeWindowHours}`,
        {
          credentials: 'include',
        }
      );

      if (!response.ok) {
        throw new Error('Failed to fetch metrics');
      }

      const data = await response.json();
      setMetrics(data);
    } catch (err) {
      logger.error('Failed to fetch search metrics', err);
      setError('Failed to load metrics');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="bg-card p-6 rounded-xl border border-border animate-pulse">
            <div className="h-4 bg-muted rounded w-1/2 mb-4"></div>
            <div className="h-8 bg-muted rounded w-3/4"></div>
          </div>
        ))}
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="bg-destructive/10 border border-destructive/20 rounded-xl p-6 flex items-center gap-3">
        <AlertCircle className="w-5 h-5 text-destructive" />
        <p className="text-sm text-destructive">{error || 'No metrics available'}</p>
      </div>
    );
  }

  const metricCards = [
    {
      label: 'Total Searches',
      value: metrics.total_searches.toLocaleString(),
      icon: Search,
      color: 'text-blue-500',
      bgColor: 'bg-blue-500/10',
    },
    {
      label: 'Click-Through Rate',
      value: `${(metrics.ctr * 100).toFixed(1)}%`,
      icon: MousePointer,
      color: 'text-green-500',
      bgColor: 'bg-green-500/10',
    },
    {
      label: 'Mean Reciprocal Rank',
      value: metrics.mrr.toFixed(3),
      icon: TrendingUp,
      color: 'text-purple-500',
      bgColor: 'bg-purple-500/10',
    },
    {
      label: 'Avg Dwell Time',
      value: `${metrics.avg_dwell_time.toFixed(1)}s`,
      icon: Clock,
      color: 'text-orange-500',
      bgColor: 'bg-orange-500/10',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Main Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {metricCards.map((metric, index) => (
          <div
            key={index}
            className="bg-card p-6 rounded-xl border border-border hover:shadow-lg transition-shadow"
          >
            <div className="flex items-center justify-between mb-4">
              <span className="text-sm font-medium text-muted-foreground">
                {metric.label}
              </span>
              <div className={`p-2 rounded-lg ${metric.bgColor}`}>
                <metric.icon className={`w-5 h-5 ${metric.color}`} />
              </div>
            </div>
            <div className="text-3xl font-bold text-foreground">{metric.value}</div>
          </div>
        ))}
      </div>

      {/* Detailed Metrics */}
      <div className="bg-card p-6 rounded-xl border border-border">
        <h3 className="text-lg font-semibold mb-4">Search Quality Details</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <div className="text-sm text-muted-foreground mb-1">Precision@3</div>
            <div className="text-2xl font-bold">{(metrics.precision_at_3 * 100).toFixed(1)}%</div>
            <div className="text-xs text-muted-foreground mt-1">
              Relevant results in top 3
            </div>
          </div>
          <div>
            <div className="text-sm text-muted-foreground mb-1">Precision@5</div>
            <div className="text-2xl font-bold">{(metrics.precision_at_5 * 100).toFixed(1)}%</div>
            <div className="text-xs text-muted-foreground mt-1">
              Relevant results in top 5
            </div>
          </div>
          <div>
            <div className="text-sm text-muted-foreground mb-1">Searches with Clicks</div>
            <div className="text-2xl font-bold">{metrics.searches_with_clicks}</div>
            <div className="text-xs text-muted-foreground mt-1">
              Out of {metrics.total_searches} total
            </div>
          </div>
        </div>
      </div>

      {/* Time Period Info */}
      <div className="text-sm text-muted-foreground text-center">
        Showing metrics for the last {timeWindowHours} hours
      </div>
    </div>
  );
}
