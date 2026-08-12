'use client';

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { getContradictions, type Contradiction } from '@/lib/api';
import PageWrapper from '@/components/PageWrapper';
import {
  AlertTriangle,
  AlertCircle,
  ChevronRight,
  FileText,
  ExternalLink,
  Loader2,
  CheckCircle2,
  XCircle,
  Info,
  Sparkles,
  ArrowRight,
  Undo2,
} from 'lucide-react';
import { logger } from '@/lib/logger';

type SeverityFilter = 'all' | 'high' | 'medium' | 'low';

interface ResolutionRecord {
  action: 'keep-both' | 'prefer-document' | 'merge';
  preferredDocumentId?: string;
  resolvedAt: string;
}

function getContradictionId(contradiction: Contradiction): string {
  return [contradiction.document1.id, contradiction.document2.id].sort().join(':');
}

function loadResolutions(vaultId: string): Record<string, ResolutionRecord> {
  if (typeof window === 'undefined') {
    return {};
  }

  try {
    return JSON.parse(
      localStorage.getItem(`vault:${vaultId}:contradiction-resolutions`) || '{}'
    ) as Record<string, ResolutionRecord>;
  } catch {
    return {};
  }
}

function saveResolutions(
  vaultId: string,
  resolutions: Record<string, ResolutionRecord>
): void {
  if (typeof window === 'undefined') {
    return;
  }

  localStorage.setItem(
    `vault:${vaultId}:contradiction-resolutions`,
    JSON.stringify(resolutions)
  );
}

export default function ContradictionsPage() {
  const params = useParams();
  const router = useRouter();
  const vaultId = params.id as string;

  const [contradictions, setContradictions] = useState<Contradiction[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<SeverityFilter>('all');
  const [selectedContradictionId, setSelectedContradictionId] = useState<string | null>(
    null
  );
  const [pendingRemovalId, setPendingRemovalId] = useState<string | null>(null);
  const [resolutions, setResolutions] = useState<Record<string, ResolutionRecord>>({});
  const [notice, setNotice] = useState<string | null>(null);

  const loadContradictions = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await getContradictions(vaultId, 0.6, 0.95);
      setContradictions(response.contradictions || []);
      setResolutions(loadResolutions(vaultId));
    } catch (err) {
      logger.error('Failed to load contradictions', err, { vaultId });
      setError('Failed to load contradictions. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }, [vaultId]);

  useEffect(() => {
    void loadContradictions();
  }, [loadContradictions]);

  const getSeverityColor = (score: number) => {
    if (score >= 0.8) {
      return {
        bg: 'bg-red-100',
        text: 'text-red-700',
        border: 'border-red-300',
        label: 'High',
      };
    }
    if (score >= 0.6) {
      return {
        bg: 'bg-orange-100',
        text: 'text-orange-700',
        border: 'border-orange-300',
        label: 'Medium',
      };
    }
    return {
      bg: 'bg-yellow-100',
      text: 'text-yellow-700',
      border: 'border-yellow-300',
      label: 'Low',
    };
  };

  const visibleContradictions = useMemo(
    () =>
      contradictions.filter((contradiction) => {
        const contradictionId = getContradictionId(contradiction);
        if (resolutions[contradictionId]) {
          return false;
        }

        if (filter === 'high') {
          return contradiction.contradiction_score >= 0.8;
        }
        if (filter === 'medium') {
          return (
            contradiction.contradiction_score >= 0.6 &&
            contradiction.contradiction_score < 0.8
          );
        }
        if (filter === 'low') {
          return contradiction.contradiction_score < 0.6;
        }
        return true;
      }),
    [contradictions, filter, resolutions]
  );

  const resolvedCount = useMemo(
    () =>
      contradictions.filter((contradiction) =>
        Boolean(resolutions[getContradictionId(contradiction)])
      ).length,
    [contradictions, resolutions]
  );

  const persistResolution = (
    contradiction: Contradiction,
    resolution: ResolutionRecord,
    successMessage: string
  ) => {
    const contradictionId = getContradictionId(contradiction);
    const nextResolutions = {
      ...resolutions,
      [contradictionId]: resolution,
    };
    setResolutions(nextResolutions);
    saveResolutions(vaultId, nextResolutions);
    setPendingRemovalId(null);
    setSelectedContradictionId(null);
    setNotice(successMessage);
  };

  const handleKeepBoth = (contradiction: Contradiction) => {
    persistResolution(
      contradiction,
      {
        action: 'keep-both',
        resolvedAt: new Date().toISOString(),
      },
      'Marked as reviewed. Both documents will remain in the vault.'
    );
  };

  const handlePreferDocument = (
    contradiction: Contradiction,
    preferredDocumentId: string
  ) => {
    const preferredTitle =
      contradiction.document1.id === preferredDocumentId
        ? contradiction.document1.title
        : contradiction.document2.title;

    persistResolution(
      contradiction,
      {
        action: 'prefer-document',
        preferredDocumentId,
        resolvedAt: new Date().toISOString(),
      },
      `Marked "${preferredTitle}" as the preferred source.`
    );
  };

  const handleMerge = (contradiction: Contradiction) => {
    const draftKey = `vault:${vaultId}:compose-note-draft`;
    const draftTitle = `Merged Notes: ${contradiction.document1.title} + ${contradiction.document2.title}`;
    const draftContent = [
      `# Merge Review`,
      '',
      `Source A: ${contradiction.document1.title}`,
      contradiction.document1.content_preview,
      '',
      `Source B: ${contradiction.document2.title}`,
      contradiction.document2.content_preview,
      '',
      'AI contradiction summary:',
      contradiction.explanation,
      '',
      'Merged conclusion:',
      '- ',
    ].join('\n');

    localStorage.setItem(
      draftKey,
      JSON.stringify({ title: draftTitle, content: draftContent })
    );

    persistResolution(
      contradiction,
      {
        action: 'merge',
        resolvedAt: new Date().toISOString(),
      },
      'Opened a merge draft note for this contradiction.'
    );

    router.push(`/vault/${vaultId}?compose=note&draft=merge`);
  };

  const undoLastResolution = () => {
    const entries = Object.entries(resolutions).sort(
      (left, right) =>
        new Date(right[1].resolvedAt).getTime() - new Date(left[1].resolvedAt).getTime()
    );

    if (entries.length === 0) {
      return;
    }

    const [latestId] = entries[0];
    const nextResolutions = { ...resolutions };
    delete nextResolutions[latestId];
    setResolutions(nextResolutions);
    saveResolutions(vaultId, nextResolutions);
    setNotice('Restored the most recently resolved contradiction.');
  };

  if (isLoading) {
    return (
      <PageWrapper
        vaultId={vaultId}
        title="Contradictions"
        subtitle="AI-detected contradictions in your knowledge base"
      >
        <div className="flex min-h-[400px] items-center justify-center">
          <div className="text-center">
            <Loader2 className="mx-auto mb-4 h-10 w-10 animate-spin text-primary" />
            <p className="text-muted-foreground">Analyzing contradictions...</p>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Contradictions"
      subtitle="AI-detected contradictions in your knowledge base"
      actions={
        <div className="flex items-center gap-2">
          <div className="flex items-center overflow-hidden rounded-lg border border-border bg-card">
            {(['all', 'high', 'medium', 'low'] as const).map((value) => (
              <button
                key={value}
                onClick={() => setFilter(value)}
                className={`px-3 py-1.5 text-sm font-medium transition-colors ${
                  filter === value
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:bg-muted'
                }`}
              >
                {value.charAt(0).toUpperCase() + value.slice(1)}
              </button>
            ))}
          </div>
          {resolvedCount > 0 && (
            <button
              onClick={undoLastResolution}
              className="flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-1.5 text-sm transition-colors hover:bg-muted"
            >
              <Undo2 className="h-4 w-4" />
              Undo Last
            </button>
          )}
          <button
            onClick={loadContradictions}
            className="flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-1.5 text-sm transition-colors hover:bg-muted"
          >
            <Sparkles className="h-4 w-4" />
            Re-analyze
          </button>
        </div>
      }
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {error && (
          <div className="flex items-start gap-3 rounded-xl border border-destructive/20 bg-destructive/10 p-4">
            <AlertCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-destructive" />
            <div>
              <p className="font-medium text-destructive">Error loading contradictions</p>
              <p className="mt-1 text-sm text-muted-foreground">{error}</p>
            </div>
          </div>
        )}

        {notice && (
          <div
            aria-live="polite"
            className="rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700"
          >
            {notice}
          </div>
        )}

        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 dark:border-red-800 dark:bg-red-900/20">
            <div className="mb-2 flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-red-600" />
              <span className="text-sm font-medium text-red-700 dark:text-red-400">
                High Severity
              </span>
            </div>
            <p className="text-2xl font-bold text-red-900 dark:text-red-300">
              {visibleContradictions.filter((item) => item.contradiction_score >= 0.8).length}
            </p>
          </div>
          <div className="rounded-xl border border-orange-200 bg-orange-50 p-4 dark:border-orange-800 dark:bg-orange-900/20">
            <div className="mb-2 flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-orange-600" />
              <span className="text-sm font-medium text-orange-700 dark:text-orange-400">
                Medium
              </span>
            </div>
            <p className="text-2xl font-bold text-orange-900 dark:text-orange-300">
              {
                visibleContradictions.filter(
                  (item) =>
                    item.contradiction_score >= 0.6 &&
                    item.contradiction_score < 0.8
                ).length
              }
            </p>
          </div>
          <div className="rounded-xl border border-yellow-200 bg-yellow-50 p-4 dark:border-yellow-800 dark:bg-yellow-900/20">
            <div className="mb-2 flex items-center gap-2">
              <Info className="h-5 w-5 text-yellow-600" />
              <span className="text-sm font-medium text-yellow-700 dark:text-yellow-400">
                Low
              </span>
            </div>
            <p className="text-2xl font-bold text-yellow-900 dark:text-yellow-300">
              {visibleContradictions.filter((item) => item.contradiction_score < 0.6).length}
            </p>
          </div>
          <div className="rounded-xl border border-green-200 bg-green-50 p-4 dark:border-green-800 dark:bg-green-900/20">
            <div className="mb-2 flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-green-600" />
              <span className="text-sm font-medium text-green-700 dark:text-green-400">
                Resolved
              </span>
            </div>
            <p className="text-2xl font-bold text-green-900 dark:text-green-300">
              {resolvedCount}
            </p>
          </div>
        </div>

        {visibleContradictions.length > 0 ? (
          <div className="space-y-4">
            {visibleContradictions.map((contradiction, index) => {
              const severity = getSeverityColor(contradiction.contradiction_score);
              const contradictionId = getContradictionId(contradiction);
              const isExpanded = selectedContradictionId === contradictionId;
              const isChoosingPreferred = pendingRemovalId === contradictionId;

              return (
                <div
                  key={contradictionId}
                  className="overflow-hidden rounded-xl border border-border bg-card transition-[border-color,box-shadow] hover:shadow-lg"
                >
                  <div className="flex items-center justify-between border-b border-border bg-muted/30 p-4">
                    <div className="flex flex-wrap items-center gap-3">
                      <div
                        className={`rounded-full border px-3 py-1 text-xs font-bold ${severity.bg} ${severity.text} ${severity.border}`}
                      >
                        {severity.label} Severity
                      </div>
                      <span className="text-sm text-muted-foreground">
                        Similarity: {(contradiction.similarity * 100).toFixed(0)}%
                      </span>
                      <span className="text-sm text-muted-foreground">
                        Contradiction: {(contradiction.contradiction_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <button
                      onClick={() =>
                        setSelectedContradictionId(
                          isExpanded ? null : contradictionId
                        )
                      }
                      className="flex items-center gap-1 text-sm text-primary hover:underline"
                    >
                      View Details
                      <ChevronRight
                        className={`h-4 w-4 transition-transform ${
                          isExpanded ? 'rotate-90' : ''
                        }`}
                      />
                    </button>
                  </div>

                  <div className="grid gap-4 p-5 md:grid-cols-2">
                    <Link
                      href={`/vault/${vaultId}/document/${contradiction.document1.id}`}
                      className="group rounded-lg border border-border bg-muted/50 p-4 transition-[border-color,box-shadow] hover:border-primary/30 hover:shadow-sm"
                    >
                      <div className="flex items-start gap-3">
                        <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-blue-100 dark:bg-blue-900/30">
                          <FileText className="h-5 w-5 text-blue-600" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <h4 className="mb-1 truncate font-semibold text-foreground transition-colors group-hover:text-primary">
                            {contradiction.document1.title}
                          </h4>
                          <p className="mb-2 line-clamp-2 text-sm text-muted-foreground">
                            {contradiction.document1.content_preview}
                          </p>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <ExternalLink className="h-3 w-3" />
                            <span>View document</span>
                          </div>
                        </div>
                      </div>
                    </Link>

                    <Link
                      href={`/vault/${vaultId}/document/${contradiction.document2.id}`}
                      className="group rounded-lg border border-border bg-muted/50 p-4 transition-[border-color,box-shadow] hover:border-primary/30 hover:shadow-sm"
                    >
                      <div className="flex items-start gap-3">
                        <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-purple-100 dark:bg-purple-900/30">
                          <FileText className="h-5 w-5 text-purple-600" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <h4 className="mb-1 truncate font-semibold text-foreground transition-colors group-hover:text-primary">
                            {contradiction.document2.title}
                          </h4>
                          <p className="mb-2 line-clamp-2 text-sm text-muted-foreground">
                            {contradiction.document2.content_preview}
                          </p>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <ExternalLink className="h-3 w-3" />
                            <span>View document</span>
                          </div>
                        </div>
                      </div>
                    </Link>
                  </div>

                  <div className="px-5 pb-5">
                    <div className="rounded-lg border border-primary/20 bg-primary/5 p-4">
                      <div className="flex items-start gap-2">
                        <Sparkles className="mt-0.5 h-4 w-4 flex-shrink-0 text-primary" />
                        <div>
                          <p className="mb-1 text-sm font-medium text-foreground">
                            AI Analysis
                          </p>
                          <p className="text-sm text-muted-foreground">
                            {contradiction.explanation}
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="border-t border-border bg-muted/20 px-5 pb-5 pt-5">
                      <h4 className="mb-3 font-semibold text-foreground">
                        Resolution Options
                      </h4>
                      <div className="grid gap-3 md:grid-cols-3">
                        <button
                          onClick={() => handleKeepBoth(contradiction)}
                          className="flex items-center justify-center gap-2 rounded-lg border border-green-300 bg-green-100 px-4 py-3 text-green-700 transition-colors hover:bg-green-200 dark:border-green-800 dark:bg-green-900/30 dark:text-green-400 dark:hover:bg-green-900/50"
                        >
                          <CheckCircle2 className="h-4 w-4" />
                          <span className="text-sm font-medium">Keep Both</span>
                        </button>
                        <button
                          onClick={() =>
                            setPendingRemovalId(
                              isChoosingPreferred ? null : contradictionId
                            )
                          }
                          className="flex items-center justify-center gap-2 rounded-lg border border-red-300 bg-red-100 px-4 py-3 text-red-700 transition-colors hover:bg-red-200 dark:border-red-800 dark:bg-red-900/30 dark:text-red-400 dark:hover:bg-red-900/50"
                        >
                          <XCircle className="h-4 w-4" />
                          <span className="text-sm font-medium">Prefer One</span>
                        </button>
                        <button
                          onClick={() => handleMerge(contradiction)}
                          className="flex items-center justify-center gap-2 rounded-lg border border-blue-300 bg-blue-100 px-4 py-3 text-blue-700 transition-colors hover:bg-blue-200 dark:border-blue-800 dark:bg-blue-900/30 dark:text-blue-400 dark:hover:bg-blue-900/50"
                        >
                          <ArrowRight className="h-4 w-4" />
                          <span className="text-sm font-medium">Merge Into Note</span>
                        </button>
                      </div>

                      {isChoosingPreferred && (
                        <div className="mt-4 rounded-lg border border-border bg-card p-4">
                          <p className="mb-3 text-sm font-medium text-foreground">
                            Choose the document you want to treat as the preferred source.
                          </p>
                          <div className="grid gap-3 md:grid-cols-2">
                            <button
                              onClick={() =>
                                handlePreferDocument(
                                  contradiction,
                                  contradiction.document1.id
                                )
                              }
                              className="rounded-lg border border-border px-4 py-3 text-left transition-colors hover:bg-muted"
                            >
                              <p className="font-medium text-foreground">
                                Keep &quot;{contradiction.document1.title}&quot;
                              </p>
                              <p className="mt-1 text-sm text-muted-foreground">
                                Mark the first document as the source of truth.
                              </p>
                            </button>
                            <button
                              onClick={() =>
                                handlePreferDocument(
                                  contradiction,
                                  contradiction.document2.id
                                )
                              }
                              className="rounded-lg border border-border px-4 py-3 text-left transition-colors hover:bg-muted"
                            >
                              <p className="font-medium text-foreground">
                                Keep &quot;{contradiction.document2.title}&quot;
                              </p>
                              <p className="mt-1 text-sm text-muted-foreground">
                                Mark the second document as the source of truth.
                              </p>
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        ) : (
          <div className="rounded-xl border border-border bg-card py-16 text-center">
            <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
              <CheckCircle2 className="h-10 w-10 text-green-600" />
            </div>
            <h3 className="mb-2 text-xl font-semibold text-foreground">
              No Contradictions Found
            </h3>
            <p className="mx-auto mb-6 max-w-md text-muted-foreground">
              Your knowledge base looks consistent right now. Neuravault will keep
              checking as you add more content.
            </p>
            <Link
              href={`/vault/${vaultId}/search`}
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-primary-foreground transition-colors hover:bg-primary/90"
            >
              Review Documents
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        )}
      </div>
    </PageWrapper>
  );
}
