import React from 'react';

export function DocumentSkeleton() {
  return (
    <div className="bg-card rounded-xl border border-border p-5 animate-pulse">
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-lg bg-muted" />
        <div className="flex-1">
          <div className="h-4 w-3/4 bg-muted rounded mb-2" />
          <div className="h-3 w-1/2 bg-muted rounded mb-3" />
          <div className="space-y-2">
            <div className="h-2 w-full bg-muted rounded" />
            <div className="h-2 w-5/6 bg-muted rounded" />
            <div className="h-2 w-4/6 bg-muted rounded" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function SearchResultsSkeleton({ count = 5 }: { count?: number }) {
  return (
    <div className="space-y-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="bg-card rounded-xl border border-border p-5 animate-pulse">
          <div className="flex items-start gap-4">
            <div className="w-8 h-8 rounded-lg bg-muted flex-shrink-0" />
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-2">
                <div className="h-6 w-20 bg-muted rounded-full" />
                <div className="h-4 w-32 bg-muted rounded" />
              </div>
              <div className="h-4 w-3/4 bg-muted rounded mb-2" />
              <div className="space-y-2">
                <div className="h-2 w-full bg-muted rounded" />
                <div className="h-2 w-5/6 bg-muted rounded" />
                <div className="h-2 w-4/6 bg-muted rounded" />
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export function GraphSkeleton() {
  return (
    <div className="w-full h-[700px] bg-card rounded-xl border border-border overflow-hidden animate-pulse">
      <div className="w-full h-full flex items-center justify-center">
        <div className="relative w-96 h-96">
          {/* Center node */}
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-16 h-16 rounded-full bg-muted" />
          {/* Surrounding nodes */}
          {[0, 60, 120, 180, 240, 300].map((angle, i) => {
            const x = Math.cos((angle * Math.PI) / 180) * 150;
            const y = Math.sin((angle * Math.PI) / 180) * 150;
            return (
              <div
                key={i}
                className="absolute w-12 h-12 rounded-full bg-muted"
                style={{
                  top: `calc(50% + ${y}px - 24px)`,
                  left: `calc(50% + ${x}px - 24px)`
                }}
              />
            );
          })}
          {/* Connection lines */}
          <svg className="absolute inset-0 w-full h-full">
            {[0, 60, 120, 180, 240, 300].map((angle, i) => {
              const x = Math.cos((angle * Math.PI) / 180) * 150;
              const y = Math.sin((angle * Math.PI) / 180) * 150;
              return (
                <line
                  key={i}
                  x1="50%"
                  y1="50%"
                  x2={`calc(50% + ${x}px)`}
                  y2={`calc(50% + ${y}px)`}
                  stroke="hsl(var(--muted))"
                  strokeWidth="2"
                  opacity="0.5"
                />
              );
            })}
          </svg>
        </div>
      </div>
    </div>
  );
}

export function ChatSkeleton() {
  return (
    <div className="space-y-4 animate-pulse">
      {/* User message */}
      <div className="flex justify-end">
        <div className="max-w-2xl bg-primary/10 rounded-2xl p-4">
          <div className="h-4 w-64 bg-muted rounded mb-2" />
          <div className="h-3 w-32 bg-muted rounded" />
        </div>
      </div>
      {/* AI response */}
      <div className="flex justify-start">
        <div className="max-w-2xl bg-card rounded-2xl border border-border p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-6 h-6 rounded bg-muted" />
            <div className="h-4 w-20 bg-muted rounded" />
          </div>
          <div className="space-y-2">
            <div className="h-2 w-full bg-muted rounded" />
            <div className="h-2 w-5/6 bg-muted rounded" />
            <div className="h-2 w-4/6 bg-muted rounded" />
            <div className="h-2 w-3/4 bg-muted rounded" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function VaultCardSkeleton() {
  return (
    <div className="bg-card rounded-xl border border-border p-5 animate-pulse">
      <div className="flex items-start justify-between mb-3">
        <div className="w-12 h-12 rounded-xl bg-muted" />
        <div className="h-6 w-16 bg-muted rounded-full" />
      </div>
      <div className="h-5 w-3/4 bg-muted rounded mb-2" />
      <div className="h-3 w-full bg-muted rounded mb-4" />
      <div className="flex items-center gap-3">
        <div className="h-4 w-12 bg-muted rounded" />
        <div className="h-4 w-12 bg-muted rounded" />
        <div className="h-4 w-12 bg-muted rounded" />
      </div>
    </div>
  );
}

export function TagCloudSkeleton() {
  return (
    <div className="flex flex-wrap gap-2 animate-pulse">
      {Array.from({ length: 12 }).map((_, i) => (
        <div
          key={i}
          className="h-8 bg-muted rounded-full"
          style={{ width: `${Math.random() * 60 + 40}px` }}
        />
      ))}
    </div>
  );
}

export function TimelineSkeleton() {
  return (
    <div className="space-y-4 animate-pulse">
      {[1, 2, 3].map((i) => (
        <div key={i} className="bg-card rounded-xl border border-border p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <div className="w-5 h-5 rounded bg-muted" />
              <div className="h-4 w-24 bg-muted rounded" />
              <div className="h-3 w-32 bg-muted rounded" />
            </div>
            <div className="h-6 w-24 bg-muted rounded-full" />
          </div>
          <div className="flex flex-wrap gap-2 mt-3">
            {Array.from({ length: i + 2 }).map((_, j) => (
              <div key={j} className="h-10 w-20 bg-muted rounded-lg" />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export function NotificationSkeleton() {
  return (
    <div className="bg-card rounded-xl border border-border p-5 animate-pulse">
      <div className="flex items-start gap-4">
        <div className="w-10 h-10 rounded-full bg-muted flex-shrink-0" />
        <div className="flex-1">
          <div className="flex items-center justify-between mb-2">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-3 w-16 bg-muted rounded" />
          </div>
          <div className="h-3 w-full bg-muted rounded mb-2" />
          <div className="h-3 w-2/3 bg-muted rounded" />
        </div>
      </div>
    </div>
  );
}

export function MemberCardSkeleton() {
  return (
    <div className="bg-card rounded-xl border border-border p-5 animate-pulse">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-full bg-muted" />
          <div>
            <div className="h-4 w-32 bg-muted rounded mb-2" />
            <div className="h-3 w-48 bg-muted rounded" />
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="h-6 w-16 bg-muted rounded-full" />
          <div className="h-4 w-20 bg-muted rounded" />
        </div>
      </div>
    </div>
  );
}

export function StatCardSkeleton() {
  return (
    <div className="bg-card p-4 rounded-xl border border-border animate-pulse">
      <div className="w-10 h-10 rounded-lg bg-muted mb-3" />
      <div className="h-8 w-16 bg-muted rounded mb-1" />
      <div className="h-3 w-20 bg-muted rounded" />
    </div>
  );
}

export function TableRowSkeleton({ columns = 4 }: { columns?: number }) {
  return (
    <tr className="animate-pulse">
      {Array.from({ length: columns }).map((_, i) => (
        <td key={i} className="px-4 py-3">
          <div className="h-4 bg-muted rounded" />
        </td>
      ))}
    </tr>
  );
}

export function EmailSkeleton() {
  return (
    <div className="bg-card rounded-lg border border-border p-4 animate-pulse">
      <div className="flex items-start gap-3">
        <div className="w-5 h-5 rounded border-2 bg-muted flex-shrink-0" />
        <div className="flex-1">
          <div className="flex items-center justify-between mb-2">
            <div className="h-4 w-3/4 bg-muted rounded" />
            <div className="h-3 w-20 bg-muted rounded" />
          </div>
          <div className="h-3 w-1/2 bg-muted rounded mb-2" />
          <div className="h-3 w-full bg-muted rounded" />
        </div>
      </div>
    </div>
  );
}
