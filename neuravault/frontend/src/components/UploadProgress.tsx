'use client';

import React, { useEffect, useState } from 'react';
import { CheckCircle2, XCircle, Loader2, Upload } from 'lucide-react';
import { logger } from '@/lib/logger';

interface UploadProgressProps {
  taskId: string;
  filename: string;
  onComplete?: (result: any) => void;
  onError?: (error: string) => void;
}

interface ProgressData {
  state: string;
  current: number;
  total: number;
  percent: number;
  status: string;
  metadata?: Record<string, any>;
  error?: string;
  result?: any;
}

export function UploadProgress({ taskId, filename, onComplete, onError }: UploadProgressProps) {
  const [progress, setProgress] = useState<ProgressData>({
    state: 'PENDING',
    current: 0,
    total: 100,
    percent: 0,
    status: 'Starting upload...'
  });

  useEffect(() => {
    let intervalId: NodeJS.Timeout;

    const pollProgress = async () => {
      try {
        const response = await fetch(`/api/v1/tasks/${taskId}/progress`, {
          credentials: 'include'
        });

        if (!response.ok) {
          throw new Error('Failed to fetch progress');
        }

        const data: ProgressData = await response.json();
        setProgress(data);

        // Stop polling if task is complete or failed
        if (data.state === 'SUCCESS') {
          clearInterval(intervalId);
          onComplete?.(data.result);
        } else if (data.state === 'FAILURE') {
          clearInterval(intervalId);
          onError?.(data.error || 'Upload failed');
        }
      } catch (error) {
        logger.error('Error polling progress', error, { taskId });
        clearInterval(intervalId);
        onError?.('Failed to track upload progress');
      }
    };

    // Poll every 500ms
    intervalId = setInterval(pollProgress, 500);
    pollProgress(); // Initial poll

    return () => clearInterval(intervalId);
  }, [taskId, onComplete, onError]);

  const getStatusIcon = () => {
    switch (progress.state) {
      case 'SUCCESS':
        return <CheckCircle2 className="w-5 h-5 text-green-600" />;
      case 'FAILURE':
        return <XCircle className="w-5 h-5 text-red-600" />;
      case 'PROGRESS':
      case 'PENDING':
        return <Loader2 className="w-5 h-5 text-blue-600 animate-spin" />;
      default:
        return <Upload className="w-5 h-5 text-gray-600" />;
    }
  };

  const getStatusColor = () => {
    switch (progress.state) {
      case 'SUCCESS':
        return 'bg-green-600';
      case 'FAILURE':
        return 'bg-red-600';
      case 'PROGRESS':
        return 'bg-blue-600';
      default:
        return 'bg-gray-400';
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4 shadow-sm">
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 mt-1">
          {getStatusIcon()}
        </div>

        <div className="flex-1 min-w-0">
          {/* Filename */}
          <p className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
            {filename}
          </p>

          {/* Status message */}
          <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
            {progress.status}
          </p>

          {/* Progress bar */}
          {progress.state !== 'SUCCESS' && progress.state !== 'FAILURE' && (
            <div className="mt-3">
              <div className="flex items-center justify-between text-xs text-gray-600 dark:text-gray-400 mb-1">
                <span>{progress.percent}%</span>
                {progress.metadata?.chunk_count && (
                  <span>{progress.metadata.chunk_count} chunks</span>
                )}
              </div>
              <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2 overflow-hidden">
                <div
                  className={`h-full ${getStatusColor()} transition-all duration-300 ease-out`}
                  style={{ width: `${progress.percent}%` }}
                />
              </div>
            </div>
          )}

          {/* Error message */}
          {progress.state === 'FAILURE' && progress.error && (
            <p className="text-xs text-red-600 dark:text-red-400 mt-2">
              {progress.error}
            </p>
          )}

          {/* Success message */}
          {progress.state === 'SUCCESS' && (
            <p className="text-xs text-green-600 dark:text-green-400 mt-2">
              Upload complete!
            </p>
          )}

          {/* Stage-specific metadata */}
          {progress.metadata && (
            <div className="mt-2 text-xs text-gray-500 dark:text-gray-500">
              {progress.metadata.batch && progress.metadata.total_batches && (
                <span>Batch {progress.metadata.batch} of {progress.metadata.total_batches}</span>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Multi-upload progress tracker
export function UploadProgressList({ uploads }: { uploads: Array<{ taskId: string; filename: string }> }) {
  const [completedUploads, setCompletedUploads] = useState<Set<string>>(new Set());
  const [failedUploads, setFailedUploads] = useState<Set<string>>(new Set());

  const handleComplete = (taskId: string) => {
    setCompletedUploads(prev => new Set(prev).add(taskId));
  };

  const handleError = (taskId: string) => {
    setFailedUploads(prev => new Set(prev).add(taskId));
  };

  const activeUploads = uploads.filter(
    u => !completedUploads.has(u.taskId) && !failedUploads.has(u.taskId)
  );

  if (uploads.length === 0) {
    return null;
  }

  return (
    <div className="fixed bottom-4 right-4 w-96 max-h-[80vh] overflow-y-auto space-y-2 z-50">
      {activeUploads.map(upload => (
        <UploadProgress
          key={upload.taskId}
          taskId={upload.taskId}
          filename={upload.filename}
          onComplete={() => handleComplete(upload.taskId)}
          onError={() => handleError(upload.taskId)}
        />
      ))}

      {/* Summary */}
      {(completedUploads.size > 0 || failedUploads.size > 0) && (
        <div className="bg-gray-100 dark:bg-gray-800 rounded-lg p-3 text-xs text-gray-600 dark:text-gray-400">
          {completedUploads.size > 0 && (
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-green-600" />
              <span>{completedUploads.size} completed</span>
            </div>
          )}
          {failedUploads.size > 0 && (
            <div className="flex items-center gap-2 mt-1">
              <XCircle className="w-4 h-4 text-red-600" />
              <span>{failedUploads.size} failed</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
