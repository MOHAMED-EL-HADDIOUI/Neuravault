'use client';

import React, { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  ArrowLeft, FileText, Clock, Tag, Download, Share2,
  ChevronLeft, ChevronRight, X, Loader2, Trash2, AlertTriangle
} from 'lucide-react';
import { RelatedDocsSidebar } from '@/components/RelatedDocsSidebar';
import {
  getDocument, getRelatedDocuments, getDocumentChunks, deleteDocument
} from '@/lib/api';
import { useAppStore } from '@/lib/store';
import PageWrapper from '@/components/PageWrapper';

interface DocumentData {
  id: string;
  title: string;
  source_type: string;
  source_url?: string;
  status: string;
  raw_text: string;
  word_count: number;
  metadata: Record<string, unknown>;
  created_at: string;
}

interface Chunk {
  id: string;
  content: string;
  chunk_index: number;
  token_count: number;
}

interface RelatedDoc {
  id: string;
  title: string;
  source_type: string;
  similarity?: number;
}

export default function DocumentViewerPage() {
  const params = useParams();
  const router = useRouter();
  const [document, setDocument] = useState<DocumentData | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [relatedDocs, setRelatedDocs] = useState<RelatedDoc[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentChunkIndex, setCurrentChunkIndex] = useState(0);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);

  const vaultId = params.id as string;
  const documentId = params.documentId as string;
  const currentVault = useAppStore((state) => state.currentVault);

  useEffect(() => {
    async function loadData() {
      try {
        setIsLoading(true);

        // Load document
        const doc = await getDocument(documentId);
        setDocument(doc as DocumentData);

        // Load chunks
        const chunksData = await getDocumentChunks(documentId);
        setChunks(chunksData.chunks || []);

        // Load related documents
        const related = await getRelatedDocuments(documentId, vaultId);
        setRelatedDocs(related);

      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load document');
      } finally {
        setIsLoading(false);
      }
    }

    if (documentId && vaultId) {
      loadData();
    }
  }, [documentId, vaultId]);

  const handleDelete = async () => {
    if (!document) return;
    setIsDeleting(true);
    try {
      await deleteDocument(documentId);
      router.push(`/vault/${vaultId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete document');
      setIsDeleting(false);
      setShowDeleteConfirm(false);
    }
  };

  const formatDate = (dateStr: string) => {
    if (!dateStr) return 'Unknown date';
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  };

  const getStatusBadge = (status: string) => {
    const statusColors: Record<string, string> = {
      ready: 'bg-green-100 text-green-700',
      processing: 'bg-yellow-100 text-yellow-700',
      failed: 'bg-red-100 text-red-700',
      pending: 'bg-muted text-muted-foreground'
    };
    return (
      <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColors[status] || statusColors.pending}`}>
        {status}
      </span>
    );
  };

  if (isLoading) {
    return (
      <PageWrapper vaultId={vaultId}>
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
            <p className="text-muted-foreground">Loading document...</p>
          </div>
        </div>
      </PageWrapper>
    );
  }

  if (error || !document) {
    return (
      <PageWrapper vaultId={vaultId}>
        <div className="flex items-center justify-center py-20">
          <div className="text-center max-w-md">
            <div className="w-16 h-16 bg-destructive/10 rounded-full flex items-center justify-center mx-auto mb-4">
              <FileText className="w-8 h-8 text-destructive" />
            </div>
            <h1 className="text-xl font-semibold text-foreground mb-2">Document Not Found</h1>
            <p className="text-muted-foreground mb-4">{error || 'The document could not be loaded.'}</p>
            <Link
              href={`/vault/${vaultId}`}
              className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors"
            >
              <ArrowLeft className="w-4 h-4" />
              Back to Vault
            </Link>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      vaultId={vaultId}
      title={document.title || 'Untitled Document'}
      subtitle={`${document.word_count?.toLocaleString() || 0} words`}
      showSidebar={true}
      sidebarContent={
        <RelatedDocsSidebar
          vaultId={vaultId}
          documents={relatedDocs}
          isOpen={true}
          onClose={() => {}}
        />
      }
    >
      <div className="space-y-6">
        {/* Document Meta */}
        <div className="card p-6">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <h2 className="text-lg font-semibold text-foreground mb-2">
                About this document
              </h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                <div>
                  <span className="text-muted-foreground block">Source Type</span>
                  <p className="font-medium capitalize text-foreground">{document.source_type}</p>
                </div>
                <div>
                  <span className="text-muted-foreground block">Status</span>
                  <p className="font-medium">{getStatusBadge(document.status)}</p>
                </div>
                <div>
                  <span className="text-muted-foreground block">Word Count</span>
                  <p className="font-medium text-foreground">{document.word_count?.toLocaleString() || 0}</p>
                </div>
                <div>
                  <span className="text-muted-foreground block">Created</span>
                  <p className="font-medium text-foreground">{formatDate(document.created_at)}</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Document Text */}
        <div className="card p-8">
          <div className="prose prose-gray max-w-none">
            <div className="whitespace-pre-wrap text-foreground leading-relaxed">
              {document.raw_text || 'No text content available.'}
            </div>
          </div>
        </div>

        {/* Chunk Navigation (if multiple chunks) */}
        {chunks.length > 1 && (
          <div className="flex items-center justify-between card p-4">
            <button
              onClick={() => setCurrentChunkIndex(Math.max(0, currentChunkIndex - 1))}
              disabled={currentChunkIndex === 0}
              className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-muted disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
              Previous chunk
            </button>

            <div className="text-sm text-muted-foreground">
              Chunk {currentChunkIndex + 1} of {chunks.length}
            </div>

            <button
              onClick={() => setCurrentChunkIndex(Math.min(chunks.length - 1, currentChunkIndex + 1))}
              disabled={currentChunkIndex === chunks.length - 1}
              className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-muted disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Next chunk
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>

      {/* Delete Confirmation Modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-card rounded-xl shadow-xl max-w-md w-full p-6 border border-border animate-scale-in">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 bg-destructive/10 rounded-full flex items-center justify-center">
                <AlertTriangle className="w-6 h-6 text-destructive" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-foreground">Delete Document</h3>
                <p className="text-sm text-muted-foreground mt-1">
                  Are you sure you want to delete this document?
                </p>
              </div>
            </div>
            <div className="bg-muted rounded-lg p-3 mb-6">
              <p className="text-sm font-medium text-foreground truncate">{document.title || 'Untitled Document'}</p>
              <p className="text-xs text-muted-foreground mt-1">This action cannot be undone.</p>
            </div>
            <div className="flex gap-3">
              <button
                onClick={() => setShowDeleteConfirm(false)}
                disabled={isDeleting}
                className="flex-1 px-4 py-2 border border-border text-foreground rounded-lg hover:bg-muted disabled:opacity-50 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDelete}
                disabled={isDeleting}
                className="flex-1 px-4 py-2 bg-destructive text-destructive-foreground rounded-lg hover:bg-destructive/90 disabled:opacity-50 flex items-center justify-center gap-2 transition-colors"
              >
                {isDeleting ? (
                  <><Loader2 className="w-4 h-4 animate-spin" /> Deleting...</>
                ) : (
                  'Delete'
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </PageWrapper>
  );
}
