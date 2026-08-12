'use client';

import React from 'react';

interface SkeletonProps {
  className?: string;
  variant?: 'text' | 'circular' | 'rectangular';
  width?: string | number;
  height?: string | number;
  animation?: 'pulse' | 'wave' | 'none';
}

export function Skeleton({
  className = '',
  variant = 'text',
  width,
  height,
  animation = 'pulse',
}: SkeletonProps) {
  const baseClasses = 'bg-muted';

  const variantClasses = {
    text: 'rounded',
    circular: 'rounded-full',
    rectangular: 'rounded-lg',
  };

  const animationClasses = {
    pulse: 'animate-pulse',
    wave: 'animate-shimmer',
    none: '',
  };

  const style: React.CSSProperties = {};
  if (width) style.width = typeof width === 'number' ? `${width}px` : width;
  if (height) style.height = typeof height === 'number' ? `${height}px` : height;

  return (
    <div
      className={`${baseClasses} ${variantClasses[variant]} ${animationClasses[animation]} ${className}`}
      style={style}
      aria-hidden="true"
    />
  );
}

// Pre-built skeleton components for common use cases

export function SkeletonText({ lines = 3, className = '' }: { lines?: number; className?: string }) {
  return (
    <div className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          variant="text"
          height={16}
          width={i === lines - 1 ? '80%' : '100%'}
        />
      ))}
    </div>
  );
}

export function SkeletonCard({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-card p-5 rounded-xl border border-border ${className}`}>
      <div className="flex items-start gap-4">
        <Skeleton variant="rectangular" width={48} height={48} />
        <div className="flex-1 space-y-3">
          <Skeleton variant="text" height={20} width="60%" />
          <SkeletonText lines={2} />
        </div>
      </div>
    </div>
  );
}

export function SkeletonDocumentCard({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-card p-5 rounded-xl border border-border ${className}`}>
      <div className="flex items-start gap-3 mb-3">
        <Skeleton variant="rectangular" width={40} height={40} />
        <div className="flex-1">
          <Skeleton variant="text" height={18} width="70%" className="mb-2" />
          <Skeleton variant="text" height={14} width="40%" />
        </div>
      </div>
      <SkeletonText lines={3} />
      <div className="flex items-center gap-2 mt-4">
        <Skeleton variant="rectangular" width={60} height={24} className="rounded-full" />
        <Skeleton variant="rectangular" width={60} height={24} className="rounded-full" />
      </div>
    </div>
  );
}

export function SkeletonSearchResult({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-card p-5 rounded-xl border border-border ${className}`}>
      <div className="flex items-start gap-4">
        <Skeleton variant="circular" width={32} height={32} />
        <div className="flex-1 space-y-3">
          <div className="flex items-center gap-2">
            <Skeleton variant="rectangular" width={60} height={20} className="rounded-full" />
            <Skeleton variant="text" height={16} width="30%" />
          </div>
          <Skeleton variant="text" height={20} width="80%" />
          <SkeletonText lines={2} />
        </div>
      </div>
    </div>
  );
}

export function SkeletonTable({ rows = 5, columns = 4, className = '' }: { rows?: number; columns?: number; className?: string }) {
  return (
    <div className={`space-y-3 ${className}`}>
      {/* Header */}
      <div className="flex gap-4 pb-3 border-b border-border">
        {Array.from({ length: columns }).map((_, i) => (
          <Skeleton key={i} variant="text" height={16} width={`${100 / columns}%`} />
        ))}
      </div>
      {/* Rows */}
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div key={rowIndex} className="flex gap-4">
          {Array.from({ length: columns }).map((_, colIndex) => (
            <Skeleton key={colIndex} variant="text" height={16} width={`${100 / columns}%`} />
          ))}
        </div>
      ))}
    </div>
  );
}

export function SkeletonAvatar({ size = 40, className = '' }: { size?: number; className?: string }) {
  return <Skeleton variant="circular" width={size} height={size} className={className} />;
}

export function SkeletonButton({ className = '' }: { className?: string }) {
  return <Skeleton variant="rectangular" height={40} width={120} className={`rounded-xl ${className}`} />;
}

export function SkeletonGraph({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-card p-6 rounded-xl border border-border ${className}`}>
      <Skeleton variant="text" height={24} width="40%" className="mb-6" />
      <div className="space-y-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex items-center gap-3">
            <Skeleton variant="circular" width={48} height={48} />
            <div className="flex-1">
              <Skeleton variant="text" height={16} width="60%" className="mb-2" />
              <Skeleton variant="text" height={12} width="40%" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function SkeletonDashboard({ className = '' }: { className?: string }) {
  return (
    <div className={`space-y-8 ${className}`}>
      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="bg-card p-4 rounded-xl border border-border">
            <Skeleton variant="rectangular" width={40} height={40} className="mb-3 rounded-lg" />
            <Skeleton variant="text" height={24} width="60%" className="mb-2" />
            <Skeleton variant="text" height={14} width="40%" />
          </div>
        ))}
      </div>

      {/* Main content */}
      <div className="grid lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
        <div className="space-y-4">
          <SkeletonGraph />
        </div>
      </div>
    </div>
  );
}
