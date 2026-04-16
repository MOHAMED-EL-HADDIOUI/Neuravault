'use client';

import React, { useState } from 'react';
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut, FileText, MessageSquare } from 'lucide-react';
import { Annotation } from '@/lib/api';

interface Chunk {
  id: string;
  content: string;
  chunk_index: number;
}

interface Props {
  documentId: string;
  title: string;
  chunks: Chunk[];
  annotations?: Annotation[];
  onAddAnnotation?: (chunkId: string, text: string) => void;
}

export function DocumentViewer({
  documentId,
  title,
  chunks,
  annotations = [],
  onAddAnnotation,
}: Props) {
  const [currentChunk, setCurrentChunk] = useState(0);
  const [fontSize, setFontSize] = useState(16);
  const [showAnnotations, setShowAnnotations] = useState(true);

  const totalChunks = chunks.length;
  const chunk = chunks[currentChunk];
  const chunkAnnotations = annotations.filter((a) => a.chunk_id === chunks[currentChunk]?.id);

  const goNext = () => {
    if (currentChunk < totalChunks - 1) setCurrentChunk((c) => c + 1);
  };

  const goPrev = () => {
    if (currentChunk > 0) setCurrentChunk((c) => c - 1);
  };

  if (!chunk) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        <FileText className="w-12 h-12 mx-auto mb-4 text-muted" />
        <p>No content available</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-4 py-2 border-b border-border bg-card">
        <div className="flex items-center gap-2">
          <button
            onClick={goPrev}
            disabled={currentChunk === 0}
            aria-label="Go to previous chunk"
            className="p-2.5 rounded hover:bg-muted disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-sm text-foreground">
            Chunk {currentChunk + 1} of {totalChunks}
          </span>
          <button
            onClick={goNext}
            disabled={currentChunk === totalChunks - 1}
            aria-label="Go to next chunk"
            className="p-2.5 rounded hover:bg-muted disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setFontSize((s) => Math.max(12, s - 2))}
            aria-label="Decrease font size"
            className="p-2.5 rounded hover:bg-muted"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <span className="text-xs text-muted-foreground w-8 text-center">{fontSize}px</span>
          <button
            onClick={() => setFontSize((s) => Math.min(24, s + 2))}
            aria-label="Increase font size"
            className="p-2.5 rounded hover:bg-muted"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            onClick={() => setShowAnnotations(!showAnnotations)}
            aria-label={showAnnotations ? 'Hide annotations' : 'Show annotations'}
            className={`p-2.5 rounded ${
              showAnnotations ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
            }`}
          >
            <MessageSquare className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-auto">
        <div
          className="max-w-3xl mx-auto p-8"
          style={{ fontSize: `${fontSize}px`, lineHeight: '1.8' }}
        >
          <h1 className="text-2xl font-bold text-foreground mb-6">{title}</h1>
          <div className="prose prose-gray max-w-none">
            <p className="text-foreground whitespace-pre-wrap">{chunk.content}</p>
          </div>

          {showAnnotations && chunkAnnotations.length > 0 && (
            <div className="mt-8 space-y-3">
              <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                <MessageSquare className="w-4 h-4" />
                Annotations ({chunkAnnotations.length})
              </h3>
              {chunkAnnotations.map((ann) => (
                <div
                  key={ann.id}
                  className="p-4 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg"
                >
                  <p className="text-sm text-foreground mb-2">{ann.content}</p>
                  <div className="text-xs text-muted-foreground">
                    {ann.user_name || ann.user_email} &middot;{' '}
                    {new Date(ann.created_at).toLocaleDateString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="px-4 py-3 border-t border-border bg-card">
        <div className="flex items-center gap-2">
          <div className="flex-1 h-1.5 bg-muted rounded-full overflow-hidden">
            <div
              className="h-full bg-primary rounded-full transition-all"
              style={{ width: `${((currentChunk + 1) / totalChunks) * 100}%` }}
            />
          </div>
          <span className="text-xs text-muted-foreground">
            {Math.round(((currentChunk + 1) / totalChunks) * 100)}%
          </span>
        </div>
      </div>
    </div>
  );
}
