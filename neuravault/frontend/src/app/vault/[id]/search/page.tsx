'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { Filter } from 'lucide-react';
import { SemanticSearchBar } from '@/components/SemanticSearchBar';
import PageWrapper from '@/components/PageWrapper';
import { useAppStore } from '@/lib/store';
import Link from 'next/link';

export default function VaultSearchPage() {
  const params = useParams();
  const vaultId = params.id as string;
  const currentVault = useAppStore((state) => state.currentVault);
  const searchResults = useAppStore((state) => state.searchResults);

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Semantic Search"
      subtitle="Search across your entire vault using natural language. Powered by Gemini Embedding 2."
    >
      <div className="max-w-4xl mx-auto">
        <SemanticSearchBar vaultId={vaultId} />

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
              {searchResults.map((result: any, index: number) => (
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

