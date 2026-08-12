'use client';

import React, { useState, useRef, useEffect, useCallback } from 'react';
import { searchVault, SearchResult } from '@/lib/api';
import { useAppStore } from '@/lib/store';
import { Search, X, Sparkles, Clock, ArrowRight, FileText, Loader2 } from 'lucide-react';
import { SearchResultsSkeleton } from './Skeletons';
import { highlightSearchTerms, extractSnippet } from '@/lib/highlight';
import { logger } from '@/lib/logger';
import { useSuccessToast, useErrorToast } from './Toast';

interface Props {
  vaultId: string;
  onResultsChange?: (results: SearchResult[]) => void;
}

export function SemanticSearchBar({ vaultId, onResultsChange }: Props) {
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [recentSearches, setRecentSearches] = useState<string[]>([]);
  const [isFocused, setIsFocused] = useState(false);
  const [showRecent, setShowRecent] = useState(false);
  const setSearchResults = useAppStore((state) => state.setSearchResults);
  const inputRef = useRef<HTMLInputElement>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const showSuccess = useSuccessToast();
  const showError = useErrorToast();

  // Keyboard shortcut: Ctrl+K or Cmd+K to focus search
  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      inputRef.current?.focus();
    }
  }, []);

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node) &&
        !inputRef.current?.contains(event.target as Node)
      ) {
        setShowRecent(false);
        setIsFocused(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Load recent searches from localStorage
  useEffect(() => {
    const saved = localStorage.getItem('recentSearches');
    if (saved) {
      setRecentSearches(JSON.parse(saved));
    }
  }, []);

  const saveRecentSearch = (searchQuery: string) => {
    const updated = [searchQuery, ...recentSearches.filter(s => s !== searchQuery)].slice(0, 5);
    setRecentSearches(updated);
    localStorage.setItem('recentSearches', JSON.stringify(updated));
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setIsLoading(true);
    try {
      const searchResults = await searchVault(query, vaultId, 10);
      setResults(searchResults);
      setSearchResults(searchResults);
      onResultsChange?.(searchResults);
      saveRecentSearch(query);

      if (searchResults.length === 0) {
        showError('No results found', 'Try different keywords or upload more content.');
      } else {
        showSuccess('Search complete', `Found ${searchResults.length} result${searchResults.length === 1 ? '' : 's'}`);
      }
    } catch (error) {
      logger.apiError('/search', error, { query, vaultId });
      showError('Search failed', 'Unable to search your vault. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const clearSearch = () => {
    setQuery('');
    setResults([]);
    setSearchResults([]);
    inputRef.current?.focus();
  };

  const getSimilarityColor = (similarity: number) => {
    if (similarity >= 0.9) return 'text-success bg-success/10 border-success/20';
    if (similarity >= 0.7) return 'text-primary bg-primary/10 border-primary/20';
    return 'text-muted-foreground bg-muted border-border';
  };

  return (
    <div className="w-full">
      <form onSubmit={handleSearch} className="relative" role="search" aria-label="Search your knowledge vault">
        {/* Visually hidden label for screen readers */}
        <label htmlFor="semantic-search-input" className="sr-only">
          Search your knowledge vault
        </label>
        <div className={`relative flex items-center transition-transform duration-200 ${
          isFocused ? 'transform scale-[1.01]' : ''
        }`}>
          <div className="absolute left-4 flex items-center gap-2">
            <Search className={`w-5 h-5 transition-colors ${isFocused ? 'text-primary' : 'text-muted-foreground'}`} />
          </div>
          <input
            ref={inputRef}
            id="semantic-search-input"
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => {
              setIsFocused(true);
              setShowRecent(true);
            }}
            placeholder="Search your knowledge vault semantically…"
            aria-describedby="search-hint"
            autoComplete="off"
            className="w-full pl-12 pr-24 py-4 text-[16px] border-2 border-border rounded-2xl bg-background focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary/60 focus-visible:border-primary focus-visible:ring-4 focus-visible:ring-primary/10 transition-[border-color,box-shadow] shadow-sm placeholder:text-muted-foreground"
          />
          {/* Keyboard shortcut hint for screen readers */}
          <span id="search-hint" className="sr-only">
            Press Ctrl+K to focus search field
          </span>
          <div className="absolute right-3 flex items-center gap-2">
            {query && (
              <button
                type="button"
                onClick={clearSearch}
                aria-label="Clear search query"
                className="p-2 text-muted-foreground hover:text-foreground hover:bg-muted rounded-full transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <button
              type="submit"
              disabled={!query.trim() || isLoading}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-[background-color,box-shadow,opacity] shadow-sm hover:shadow-md flex items-center gap-2 font-medium"
            >
              {isLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <span className="hidden sm:inline">Search</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </div>
        </div>

        {/* Recent Searches Dropdown */}
        {showRecent && recentSearches.length > 0 && !query && !results.length && (
          <div ref={dropdownRef} className="absolute top-full left-0 right-0 mt-2 bg-card rounded-xl border border-border shadow-xl p-2 z-10">
            <div className="px-3 py-2 text-xs font-medium text-muted-foreground uppercase tracking-wider">
              Recent Searches
            </div>
            {recentSearches.map((search, index) => (
              <button
                key={index}
                onClick={() => {
                  setQuery(search);
                  setShowRecent(false);
                  inputRef.current?.focus();
                }}
                className="w-full px-3 py-2 text-left text-sm text-foreground hover:bg-muted rounded-lg flex items-center gap-2 transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                <Clock className="w-4 h-4 text-muted-foreground" />
                {search}
              </button>
            ))}
          </div>
        )}
      </form>

      {/* Loading Skeleton */}
      {isLoading && (
        <div className="mt-6" role="status" aria-label="Searching...">
          <div className="flex items-center gap-2 text-sm text-muted-foreground mb-4">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>Searching your vault...</span>
          </div>
          <SearchResultsSkeleton count={5} />
        </div>
      )}

      {/* Results */}
        {!isLoading && results.length > 0 && (
          <div className="mt-6 space-y-4" aria-live="polite">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Sparkles className="w-4 h-4 text-primary" />
              <span>Found <strong className="text-foreground">{results.length}</strong> results</span>
            </div>
            <button
              onClick={clearSearch}
              className="text-sm text-muted-foreground hover:text-foreground font-medium transition-colors"
            >
              Clear results
            </button>
          </div>
          <div className="space-y-3">
            {results.map((result, index) => (
              <div
                key={result.chunk_id}
                className="group p-5 bg-card rounded-xl border border-border hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5 cursor-pointer transition-[background-color,border-color,box-shadow,transform,opacity,color]"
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
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${getSimilarityColor(result.similarity)}`}>
                        {(result.similarity * 100).toFixed(0)}% match
                      </span>
                    </div>
                    <h3 className="font-semibold text-foreground mb-2 group-hover:text-primary transition-colors">
                      {result.document_title || 'Untitled'}
                    </h3>
                    <p className="text-sm text-muted-foreground leading-relaxed line-clamp-3">
                      {highlightSearchTerms(
                        extractSnippet(result.content, query, 100),
                        query
                      ).map((segment, segmentIndex) => (
                        segment.isMatch ? (
                          <mark
                            key={`${result.chunk_id}-${segmentIndex}`}
                            className="bg-yellow-200 dark:bg-yellow-900/50 px-0.5 rounded"
                          >
                            {segment.text}
                          </mark>
                        ) : (
                          <span key={`${result.chunk_id}-${segmentIndex}`}>{segment.text}</span>
                        )
                      ))}
                    </p>
                  </div>
                  <div className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                    <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center text-primary">
                      <ArrowRight className="w-4 h-4" />
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
