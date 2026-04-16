'use client';

import React from 'react';

export interface TimelinePeriod {
  period: string;
  topics: string[];
  document_count: number;
  top_document?: string;
}

interface TimelineEntry {
  date: string;
  period: string;
  topics: string[];
  document_count: number;
}

interface Props {
  periods: TimelineEntry[];
  vaultId: string;
}

export function TimelineView({ periods, vaultId }: Props) {
  if (!periods || periods.length === 0) {
    return (
      <div className="text-center py-8">
        <p className="text-muted-foreground text-sm">
          Not enough data for timeline yet. Add more documents to see topic evolution.
        </p>
      </div>
    );
  }

  const maxDocs = Math.max(...periods.map((p) => p.document_count));

  return (
    <div className="space-y-1">
      <div className="flex items-end gap-1 h-32 mb-4 px-2">
        {periods.map((period, i) => {
          const heightPct = maxDocs > 0 ? (period.document_count / maxDocs) * 100 : 0;
          return (
            <div
              key={i}
              className="flex-1 bg-primary/40 hover:bg-primary rounded-t transition-colors cursor-pointer group relative"
              style={{ height: `${Math.max(heightPct, 4)}%` }}
              title={`${period.period}: ${period.document_count} documents`}
            >
              <div className="absolute bottom-full mb-1 left-1/2 -translate-x-1/2 hidden group-hover:block bg-foreground text-background text-xs px-2 py-1 rounded whitespace-nowrap z-10">
                {period.document_count} docs
              </div>
            </div>
          );
        })}
      </div>

      <div className="space-y-3">
        {periods.slice().reverse().map((entry, i) => (
          <div
            key={i}
            className="flex items-start gap-4 p-4 bg-card rounded-lg border border-border hover:border-primary/20 transition-colors"
          >
            <div className="w-24 shrink-0 text-sm font-medium text-muted-foreground pt-1">
              {entry.period}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex flex-wrap gap-1.5 mb-2">
                {entry.topics.slice(0, 5).map((topic, j) => (
                  <span
                    key={j}
                    className="px-2 py-0.5 bg-primary/10 text-primary text-xs rounded-md font-medium"
                  >
                    {topic}
                  </span>
                ))}
                {entry.topics.length > 5 && (
                  <span className="px-2 py-0.5 bg-muted text-muted-foreground text-xs rounded-md">
                    +{entry.topics.length - 5} more
                  </span>
                )}
              </div>
              <p className="text-xs text-muted-foreground">
                {entry.document_count} document{entry.document_count !== 1 ? 's' : ''}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
