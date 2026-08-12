'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { Filter, Search, Upload, FileText, AlertCircle } from 'lucide-react';
import { SemanticSearchBar } from '@/components/SemanticSearchBar';
import { EmptyState } from '@/components/EmptyState';
import PageWrapper from '@/components/PageWrapper';
import { useAppStore } from '@/lib/store';
import { SearchResult } from '@/lib/api';
import Link from 'next/link';

export default function VaultSearchPage() {
  const params = useParams();
  const vaultId = params.id as string;
  const currentVault = useAppStore((state) => state.currentVault);
  const searchResults = useAppStore((state) => state.searchResults);
  const [hasSearched, setHasSearched] = React.useState(false);
  const [searchError, setSearchError] = React.useState<string | null>(null);

  const handleResultsChange = (results: SearchResult[]) => {
    setHasSearched(true);
    setSearchError(null);
  };

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Semantic Search"
      subtitle="Search across your entire vault using natural language. Powered by Gemini Embedding 2."
    >
      <div className="max-w-4xl mx-auto">
        <SemanticSearchBar vaultId={vaultId} onResultsChange={handleResultsChange} />

        {searchError && (
          <div className="mt-8 p-6 bg-destructive/10 border border-destructive/20 rounded-xl">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-full bg-destructive/20 flex items-center justify-center flex-shrink-0">
                <AlertCircle className="w-5 h-5 text-destructive" />
              </div>
              <div className="flex-1">
                <h3 className="font-semibold text-foreground mb-1">Search Error</h3>
                <p className="text-sm text-muted-foreground">{searchError}</p>
                <button
                  onClick={() => setSearchError(null)}
                  className="mt-3 text-sm font-medium text-primary hover:text-primary/80 transition-colors"
                >
                  Dismiss
                </button>
              </div>
            </div>
          </div>
        )}

        {!hasSearched && searchResults.length === 0 && !searchError && (
          <EmptyState
            icon={Search}
            title="Start searching your knowledge"
            description="Use natural language to find documents, notes, and insights across your entire vault. Try asking questions like 'What did I learn about machine learning?' or 'Show me notes from last month'."
            action={{
              label: "Upload your first document",
              onClick: () => document.getElementById('file-upload')?.click()
            }}
          />
        )}

        {hasSearched && searchResults.length === 0 && !searchError && (
          <EmptyState
            icon={Search}
            title="No results found"
            description="We couldn't find any documents matching your search. Try different keywords or upload more content to your vault."
            action={{
              label: "Upload document",
              onClick: () => document.getElementById('file-upload')?.click()
            }}
            secondaryAction={{
              label: "Clear search",
              onClick: () => setHasSearched(false)
            }}
          />
        )}

        {searchResults.length > 0 && (
          <div className="mt-8 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <span>Found <strong className="text-foreground">{searchResults.length}</strong> results</span>
              </div>
              <button className="flex items-center gap-2 px-3 py-1.5 text-sm border border-border rounded-lg hover:bg-muted transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                <Filter className="w-4 h-4" />
                Filters
              </button>
            </div>

            <div className="space-y-3">
              {searchResults.map((result: SearchResult, index: number) => (
                <Link
                  key={result.chunk_id}
                  href={`/vault/${vaultId}/document/${result.document_id}`}
                  className="block bg-card p-5 rounded-xl border border-border hover:border-primary/30 hover:shadow-lg transition-[background-color,border-color,box-shadow,transform,opacity,color]"
                >
                  <div className="flex items-start gap-4">
                    <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-muted flex items-center justify-center text-muted-foreground font-medium text-sm">
                      {index + 1}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary/10 text-primary border border-primary/20">
                          {result.source_type}
                        </span>
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-muted text-muted-foreground border border-border">
                          {(result.similarity * 100).toFixed(0)}% match
                        </span>
                      </div>
                      <h3 className="font-semibold text-foreground mb-2 group-hover:text-primary transition-colors">
                        {result.document_title || 'Untitled'}
                      </h3>
                      <p className="text-sm text-muted-foreground leading-relaxed line-clamp-3">
                        {result.content}
                      </p>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        )}
      </div>
    </PageWrapper>
  );
}

