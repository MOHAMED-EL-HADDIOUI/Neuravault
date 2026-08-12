'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useParams } from 'next/navigation';
import {
  Clock, TrendingUp, TrendingDown, ArrowRight,
  BarChart3, AlertCircle, Loader2, Calendar
} from 'lucide-react';
import { getTopicTimeline, getTopicDrift, TimelineData } from '@/lib/api';
import { useAppStore } from '@/lib/store';
import PageWrapper from '@/components/PageWrapper';
import { logger } from '@/lib/logger';

export default function TimelinePage() {
  const params = useParams();
  const vaultId = params.id as string;
  const currentVault = useAppStore((state) => state.currentVault);

  const [timelineData, setTimelineData] = useState<TimelineData | null>(null);
  const [driftData, setDriftData] = useState<{
    drift_score: number;
    assessment: string;
    early_topics: Record<string, number>;
    late_topics: Record<string, number>;
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedPeriod, setSelectedPeriod] = useState<number | null>(null);

  const loadTimelineData = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);

      const [timeline, drift] = await Promise.all([
        getTopicTimeline(vaultId, 6),
        getTopicDrift(vaultId)
      ]);

      setTimelineData(timeline);
      setDriftData(drift);
    } catch (err) {
      logger.error('Failed to load timeline', err, { vaultId });
      setError('Failed to load timeline data. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }, [vaultId]);

  useEffect(() => {
    void loadTimelineData();
  }, [loadTimelineData]);

  const formatDate = (dateStr: string) => {
    if (!dateStr) return '';
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short', day: 'numeric'
    });
  };

  const getDriftColor = (score: number) => {
    if (score < 0.2) return 'text-green-600 bg-green-100';
    if (score < 0.5) return 'text-blue-600 bg-blue-100';
    if (score < 0.7) return 'text-orange-600 bg-orange-100';
    return 'text-red-600 bg-red-100';
  };

  if (isLoading) {
    return (
      <PageWrapper vaultId={vaultId}>
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
            <p className="text-muted-foreground">Analyzing topic evolution...</p>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Topic Timeline"
      subtitle="Track how your knowledge evolves over time"
    >
      <div className="space-y-6">
        {error && (
          <div className="p-4 bg-destructive/10 border border-destructive/20 rounded-lg flex items-center gap-3">
            <AlertCircle className="w-5 h-5 text-destructive" />
            <p className="text-destructive">{error}</p>
          </div>
        )}

        {/* Drift Score Card */}
        {driftData && (
          <div className="card p-6">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold text-foreground mb-1">Topic Drift Score</h2>
                <p className="text-sm text-muted-foreground">How much your knowledge focus has shifted over time</p>
              </div>
              <div className={`px-4 py-2 rounded-lg ${getDriftColor(driftData.drift_score)}`}>
                <span className="text-2xl font-bold">
                  {(driftData.drift_score * 100).toFixed(0)}%
                </span>
              </div>
            </div>
            <p className="mt-4 text-sm text-muted-foreground">{driftData.assessment}</p>
          </div>
        )}

        {/* Timeline Summary */}
        {timelineData?.summary && (
          <div className="p-4 bg-primary/5 border border-primary/20 rounded-lg">
            <p className="text-foreground">{timelineData.summary}</p>
          </div>
        )}

        {/* Timeline Periods */}
        {timelineData?.timeline && timelineData.timeline.length > 0 && (
          <div>
            <h3 className="text-lg font-semibold text-foreground mb-4">Topic Timeline</h3>
            <div className="space-y-4">
              {timelineData.timeline.map((period: any, i: number) => (
                <div
                  key={i}
                  className={`p-5 rounded-xl border transition-[background-color,border-color,box-shadow,transform,opacity,color] cursor-pointer ${
                    selectedPeriod === i
                      ? 'bg-primary/5 border-primary/30'
                      : 'bg-card border-border hover:border-primary/20'
                  }`}
                  onClick={() => setSelectedPeriod(selectedPeriod === i ? null : i)}
                >
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-3">
                      <Calendar className="w-5 h-5 text-muted-foreground" />
                      <h4 className="font-medium text-foreground">{period.period}</h4>
                      <span className="text-xs text-muted-foreground">
                        {formatDate(period.start_date)} - {formatDate(period.end_date)}
                      </span>
                    </div>
                    <span className="px-3 py-1 bg-muted text-muted-foreground text-sm rounded-full">
                      {period.document_count} documents
                    </span>
                  </div>

                  {/* Topics */}
                  <div className="flex flex-wrap gap-2 mt-3">
                    {period.topics.map((topic: any, j: number) => (
                      <div
                        key={j}
                        className="px-3 py-1.5 bg-card border border-border rounded-lg"
                      >
                        <span className="text-sm font-medium text-foreground">
                          {topic.topic}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Empty State */}
        {(!timelineData?.timeline || timelineData.timeline.length === 0) && !error && (
          <div className="text-center py-16 bg-card rounded-xl border border-border">
            <Clock className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-foreground mb-2">Not enough data yet</h3>
            <p className="text-muted-foreground max-w-md mx-auto mb-6">
              Add more documents to your vault to see how your knowledge topics evolve over time.
              We need at least 5 documents to generate meaningful insights.
            </p>
          </div>
        )}
      </div>
    </PageWrapper>
  );
}

