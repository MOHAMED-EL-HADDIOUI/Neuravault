'use client';

import React from 'react';
import Link from 'next/link';
import { FileText, ExternalLink, X } from 'lucide-react';

interface RelatedDocument {
  id: string;
  title: string;
  source_type: string;
  similarity?: number;
}

interface RelatedDocsSidebarProps {
  vaultId: string;
  documents: RelatedDocument[];
  onClose?: () => void;
  isOpen?: boolean;
}

export function RelatedDocsSidebar({
  vaultId,
  documents,
  onClose,
  isOpen = true
}: RelatedDocsSidebarProps) {
  if (!isOpen) return null;

  const getSourceIcon = (sourceType: string) => {
    return <FileText className="w-4 h-4" />;
  };

  return (
    <div className="bg-card border-l border-border w-80 flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-foreground">Related Documents</h3>
          <p className="text-xs text-muted-foreground">{documents.length} suggestions</p>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="p-2.5 hover:bg-muted rounded"
            aria-label="Close related documents sidebar"
          >
            <X className="w-5 h-5 text-muted-foreground" />
          </button>
        )}
      </div>

      {/* Document List */}
      <div className="flex-1 overflow-y-auto p-2">
        {documents.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <FileText className="w-12 h-12 mx-auto mb-2 text-muted" />
            <p className="text-sm">No related documents found</p>
          </div>
        ) : (
          <div className="space-y-2">
            {documents.map((doc, index) => (
              <Link
                key={doc.id}
                href={`/vault/${vaultId}/document/${doc.id}`}
                className="block p-3 rounded-lg border border-border hover:border-primary/20 hover:bg-primary/5 transition-colors group"
              >
                <div className="flex items-start gap-3">
                  <div className="text-muted-foreground mt-0.5">
                    {getSourceIcon(doc.source_type)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h4 className="font-medium text-foreground truncate group-hover:text-primary">
                      {doc.title || 'Untitled Document'}
                    </h4>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-xs text-muted-foreground capitalize">
                        {doc.source_type}
                      </span>
                      {doc.similarity && (
                        <span className="text-xs text-primary">
                          {Math.round(doc.similarity * 100)}% match
                        </span>
                      )}
                    </div>
                  </div>
                  <ExternalLink className="w-4 h-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-border">
        <p className="text-xs text-muted-foreground text-center">
          Based on semantic similarity analysis
        </p>
      </div>
    </div>
  );
}

interface ContradictionAlertProps {
  vaultId: string;
  contradictions: Array<{
    document1: { id: string; title: string };
    document2: { id: string; title: string };
    explanation: string;
    contradiction_score: number;
  }>;
  currentDocId: string;
  onDismiss?: () => void;
}

export function ContradictionAlert({
  vaultId,
  contradictions,
  currentDocId,
  onDismiss
}: ContradictionAlertProps) {
  if (contradictions.length === 0) return null;

  const relevantContradictions = contradictions.filter(
    c => c.document1.id === currentDocId || c.document2.id === currentDocId
  );

  if (relevantContradictions.length === 0) return null;

  return (
    <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4 mb-4">
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 mt-0.5">
          <svg className="w-5 h-5 text-amber-600 dark:text-amber-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <div className="flex-1">
          <h4 className="font-medium text-amber-800 dark:text-amber-300">
            Potential Contradiction Detected
          </h4>
          <p className="text-sm text-amber-700 dark:text-amber-400 mt-1">
            {relevantContradictions[0].explanation}
          </p>
          <div className="mt-2">
            <Link
              href={`/vault/${vaultId}/document/${relevantContradictions[0].document2.id}`}
              className="text-sm font-medium text-amber-800 dark:text-amber-300 hover:text-amber-900 dark:hover:text-amber-200 underline"
            >
              View conflicting document
            </Link>
          </div>
        </div>
        {onDismiss && (
          <button
            onClick={onDismiss}
            className="text-amber-600 dark:text-amber-400 hover:text-amber-700 dark:hover:text-amber-300"
            aria-label="Dismiss contradiction alert"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>
    </div>
  );
}
