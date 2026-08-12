'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import {
  Search, MessageSquare, Network, Upload, Globe,
  Settings, FileText, Tag, Plus, FolderOpen, Clock,
  Loader2, Brain, LayoutGrid, List
} from 'lucide-react';
import { createNote, getCurrentUser, ingestFromUrl, listDocuments, uploadDocument } from '@/lib/api';
import { useAppStore } from '@/lib/store';
import PageWrapper from '@/components/PageWrapper';
import { logger } from '@/lib/logger';

interface Document {
  id: string;
  title: string;
  source_type: string;
  status: string;
  created_at: string;
  word_count?: number;
}

export default function VaultPage() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const vaultId = params.id as string;
  const userId = useAppStore((state) => state.userId);
  const currentVault = useAppStore((state) => state.currentVault);

  const [documents, setDocuments] = useState<Document[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'pdf' | 'url' | 'note' | 'audio'>('all');
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [composerMode, setComposerMode] = useState<'note' | 'url' | null>(null);
  const [noteTitle, setNoteTitle] = useState('');
  const [noteContent, setNoteContent] = useState('');
  const [sourceUrl, setSourceUrl] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    // Check authentication
    const user = getCurrentUser();
    if (!user) {
      router.push('/login');
      return;
    }

    if (!userId) {
      useAppStore.getState().setUserId(user.id);
    }
  }, [userId, router]);

  useEffect(() => {
    const composeMode = searchParams.get('compose');
    if (composeMode === 'note' || composeMode === 'url') {
      setComposerMode(composeMode);
    }
  }, [searchParams]);

  useEffect(() => {
    if (composerMode !== 'note' || typeof window === 'undefined') {
      return;
    }

    const draftKey = `vault:${vaultId}:compose-note-draft`;
    const storedDraft = localStorage.getItem(draftKey);
    if (!storedDraft) {
      return;
    }

    try {
      const draft = JSON.parse(storedDraft) as {
        title?: string;
        content?: string;
      };
      if (!noteTitle && draft.title) {
        setNoteTitle(draft.title);
      }
      if (!noteContent && draft.content) {
        setNoteContent(draft.content);
      }
      localStorage.removeItem(draftKey);
    } catch (error) {
      logger.error('Failed to load note draft', error, { vaultId });
    }
  }, [composerMode, noteContent, noteTitle, vaultId]);

  const loadDocuments = useCallback(async () => {
    try {
      setIsLoading(true);
      const docs = await listDocuments(vaultId);
      setDocuments(docs);
    } catch (err) {
      logger.error('Failed to load documents', err, { vaultId });
    } finally {
      setIsLoading(false);
    }
  }, [vaultId]);

  useEffect(() => {
    if (vaultId) {
      void loadDocuments();
    }
  }, [loadDocuments, vaultId]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files?.[0]) return;
    try {
      await uploadDocument(e.target.files[0], vaultId);
      await loadDocuments();
    } catch (err) {
      logger.error('Upload failed', err, { vaultId, filename: e.target.files?.[0]?.name });
    }
  };

  const closeComposer = () => {
    setComposerMode(null);
    setNoteTitle('');
    setNoteContent('');
    setSourceUrl('');
    if (searchParams.get('compose')) {
      router.replace(`/vault/${vaultId}`);
    }
  };

  const handleCreateNote = async () => {
    if (!noteContent.trim()) return;
    try {
      setIsSubmitting(true);
      await createNote(noteContent, noteTitle || 'Untitled Note', vaultId);
      closeComposer();
      await loadDocuments();
    } catch (err) {
      logger.error('Failed to create note', err, { vaultId, noteTitle });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleIngestUrl = async () => {
    if (!sourceUrl.trim()) return;
    try {
      setIsSubmitting(true);
      await ingestFromUrl(sourceUrl, vaultId);
      closeComposer();
      await loadDocuments();
    } catch (err) {
      logger.error('Failed to ingest URL', err, { vaultId, url: sourceUrl });
    } finally {
      setIsSubmitting(false);
    }
  };

  const filteredDocs = filter === 'all'
    ? documents
    : documents.filter(d => d.source_type === filter);

  const formatDate = (dateStr: string) => {
    if (!dateStr) return '';
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short', day: 'numeric', year: 'numeric'
    });
  };

  const getSourceIcon = (sourceType: string) => {
    const icons: Record<string, React.ReactNode> = {
      pdf: <FileText className="w-4 h-4" />,
      url: <Search className="w-4 h-4" />,
      note: <FileText className="w-4 h-4" />,
      audio: <MessageSquare className="w-4 h-4" />,
    };
    return icons[sourceType] || <FileText className="w-4 h-4" />;
  };

  const getSourceColor = (sourceType: string) => {
    const colors: Record<string, string> = {
      pdf: 'bg-red-100 text-red-700',
      url: 'bg-blue-100 text-blue-700',
      note: 'bg-green-100 text-green-700',
      audio: 'bg-purple-100 text-purple-700',
    };
    return colors[sourceType] || 'bg-muted text-muted-foreground';
  };

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      ready: 'bg-green-100 text-green-700',
      processing: 'bg-yellow-100 text-yellow-700',
      pending: 'bg-muted text-muted-foreground',
      failed: 'bg-red-100 text-red-700',
    };
    return colors[status] || colors.pending;
  };

  if (isLoading) {
    return (
      <PageWrapper vaultId={vaultId}>
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
            <p className="text-muted-foreground">Loading vault...</p>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      vaultId={vaultId}
      title={currentVault?.name || 'Vault'}
      subtitle={`${documents.length} documents`}
        actions={
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 cursor-pointer text-sm font-medium transition-colors">
              <Upload className="w-4 h-4" />
              Upload
            <input
              type="file"
              className="hidden"
              onChange={handleFileUpload}
              accept=".pdf,.docx,.txt,.md"
            />
            </label>
            <button
              onClick={() => setComposerMode('url')}
              className="flex items-center gap-2 px-4 py-2 bg-card border border-border rounded-lg hover:bg-muted text-sm transition-colors"
            >
              <Globe className="w-4 h-4" />
              Add URL
            </button>
            <button
              onClick={() => setComposerMode('note')}
              className="flex items-center gap-2 px-4 py-2 bg-card border border-border rounded-lg hover:bg-muted text-sm transition-colors"
            >
              <Plus className="w-4 h-4" />
              New Note
            </button>
          </div>
        }
    >
      <div className="space-y-6">
        {/* Toolbar */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center gap-2">
            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value as any)}
              className="px-3 py-2 bg-card border border-border rounded-lg text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary/60 focus-visible:ring-2 focus-visible:ring-primary/50 transition-colors"
            >
              <option value="all">All sources</option>
              <option value="pdf">PDFs</option>
              <option value="url">Web URLs</option>
              <option value="note">Notes</option>
              <option value="audio">Audio</option>
            </select>
            <span className="text-sm text-muted-foreground">
              {filteredDocs.length} document{filteredDocs.length !== 1 ? 's' : ''}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setViewMode('grid')}
              aria-label="Show documents in a grid"
              className={`p-2 rounded-lg transition-colors ${viewMode === 'grid' ? 'bg-primary text-primary-foreground' : 'bg-card border border-border text-muted-foreground hover:bg-muted'}`}
            >
              <LayoutGrid className="w-4 h-4" />
            </button>
            <button
              onClick={() => setViewMode('list')}
              aria-label="Show documents in a list"
              className={`p-2 rounded-lg transition-colors ${viewMode === 'list' ? 'bg-primary text-primary-foreground' : 'bg-card border border-border text-muted-foreground hover:bg-muted'}`}
            >
              <List className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Documents Grid/List */}
        {filteredDocs.length === 0 ? (
          <div className="text-center py-16 bg-card rounded-xl border border-border">
            <FolderOpen className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-medium text-foreground mb-2">No documents yet</h3>
            <p className="text-muted-foreground mb-4">Upload your first document to get started</p>
            <label className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 cursor-pointer transition-colors">
              <Upload className="w-4 h-4" />
              Upload Document
              <input type="file" className="hidden" onChange={handleFileUpload} />
            </label>
          </div>
        ) : viewMode === 'grid' ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredDocs.map((doc) => (
              <Link
                key={doc.id}
                href={`/vault/${vaultId}/document/${doc.id}`}
                className="card p-4 hover:border-primary/30 hover:shadow-lg transition-[background-color,border-color,box-shadow,transform,opacity,color] group"
              >
                <div className="flex items-start justify-between mb-3">
                  <div className={`p-2 rounded-lg ${getSourceColor(doc.source_type)}`}>
                    {getSourceIcon(doc.source_type)}
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getStatusColor(doc.status)}`}>
                    {doc.status}
                  </span>
                </div>
                <h3 className="font-medium text-foreground mb-1 truncate group-hover:text-primary transition-colors">
                  {doc.title || 'Untitled Document'}
                </h3>
                <div className="flex items-center gap-3 text-xs text-muted-foreground">
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {formatDate(doc.created_at)}
                  </span>
                  {doc.word_count && (
                    <span>{doc.word_count.toLocaleString()} words</span>
                  )}
                </div>
              </Link>
            ))}
          </div>
        ) : (
          /* List View */
          <div className="space-y-2">
            {filteredDocs.map((doc) => (
              <Link
                key={doc.id}
                href={`/vault/${vaultId}/document/${doc.id}`}
                className="flex items-center gap-4 p-4 bg-card border border-border rounded-xl hover:border-primary/30 transition-[background-color,border-color,box-shadow,transform,opacity,color] group"
              >
                <div className={`p-2 rounded-lg ${getSourceColor(doc.source_type)}`}>
                  {getSourceIcon(doc.source_type)}
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-medium text-foreground truncate group-hover:text-primary transition-colors">
                    {doc.title || 'Untitled Document'}
                  </h3>
                  <div className="flex items-center gap-3 text-xs text-muted-foreground mt-1">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {formatDate(doc.created_at)}
                    </span>
                    {doc.word_count && (
                      <span>{doc.word_count.toLocaleString()} words</span>
                    )}
                  </div>
                </div>
                <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getStatusColor(doc.status)}`}>
                  {doc.status}
                </span>
              </Link>
            ))}
          </div>
        )}

        {composerMode && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" role="dialog" aria-modal="true" aria-labelledby="composer-title">
            <div className="w-full max-w-xl rounded-2xl border border-border bg-card p-6 shadow-xl">
              <div className="flex items-center justify-between">
                <div>
                  <h2 id="composer-title" className="text-xl font-semibold text-foreground">
                    {composerMode === 'note' ? 'Create Note' : 'Add Web Content'}
                  </h2>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {composerMode === 'note'
                      ? 'Create a note directly inside this vault.'
                      : 'Ingest a URL into this vault for later search and chat.'}
                  </p>
                </div>
                <button
                  onClick={closeComposer}
                  aria-label="Close composer"
                  className="rounded-lg p-2 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                >
                  <Plus className="h-4 w-4 rotate-45" />
                </button>
              </div>

              {composerMode === 'note' ? (
                <div className="mt-6 space-y-4">
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-foreground">Title</label>
                    <input
                      value={noteTitle}
                      onChange={(event) => setNoteTitle(event.target.value)}
                      placeholder="Untitled Note"
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-foreground">Content</label>
                    <textarea
                      value={noteContent}
                      onChange={(event) => setNoteContent(event.target.value)}
                      placeholder="Write your note here..."
                      rows={8}
                      className="input min-h-40 resize-y"
                    />
                  </div>
                </div>
              ) : (
                <div className="mt-6 space-y-4">
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-foreground">URL</label>
                    <input
                      value={sourceUrl}
                      onChange={(event) => setSourceUrl(event.target.value)}
                      placeholder="https://example.com/article"
                      className="input"
                    />
                  </div>
                </div>
              )}

              <div className="mt-6 flex justify-end gap-3">
                <button
                  onClick={closeComposer}
                  className="rounded-lg border border-border px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted"
                >
                  Cancel
                </button>
                <button
                  onClick={composerMode === 'note' ? handleCreateNote : handleIngestUrl}
                  disabled={
                    isSubmitting ||
                    (composerMode === 'note' ? !noteContent.trim() : !sourceUrl.trim())
                  }
                  className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {composerMode === 'note' ? 'Save Note' : 'Import URL'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </PageWrapper>
  );
}
