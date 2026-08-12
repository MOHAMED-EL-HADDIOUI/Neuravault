'use client';

import React, { useState } from 'react';
import { Trash2, Tag, Download, CheckSquare, Square } from 'lucide-react';
import { useConfirmDialog } from './ConfirmDialog';
import { logger } from '@/lib/logger';
import { bulkDeleteDocuments, bulkTagDocuments, bulkExportDocuments } from '@/lib/api';

interface Document {
  id: string;
  title: string;
  [key: string]: any;
}

interface BulkActionsProps {
  documents: Document[];
  selectedIds: Set<string>;
  onSelectionChange: (ids: Set<string>) => void;
  onRefresh?: () => void;
}

export function BulkActions({
  documents,
  selectedIds,
  onSelectionChange,
  onRefresh,
}: BulkActionsProps) {
  const { showConfirm, ConfirmDialog } = useConfirmDialog();
  const [isProcessing, setIsProcessing] = useState(false);
  const [showTagInput, setShowTagInput] = useState(false);
  const [tagInput, setTagInput] = useState('');

  const selectedCount = selectedIds.size;
  const allSelected = documents.length > 0 && selectedIds.size === documents.length;

  const toggleSelectAll = () => {
    if (allSelected) {
      onSelectionChange(new Set());
    } else {
      onSelectionChange(new Set(documents.map(d => d.id)));
    }
  };

  const handleBulkDelete = async () => {
    const confirmed = await showConfirm({
      title: 'Delete Documents',
      message: `Are you sure you want to delete ${selectedCount} document${selectedCount > 1 ? 's' : ''}? This action cannot be undone.`,
      variant: 'danger',
      confirmText: 'Delete',
      cancelText: 'Cancel',
    });

    if (!confirmed) return;

    setIsProcessing(true);
    try {
      const result = await bulkDeleteDocuments(Array.from(selectedIds));
      onSelectionChange(new Set());
      logger.info('Bulk delete completed', { result });

      if (onRefresh) {
        onRefresh();
      }

      if (result.failed > 0) {
        logger.warn('Some documents failed to delete', { errors: result.errors });
      }
    } catch (error) {
      logger.error('Bulk delete failed', error, { count: selectedCount });
    } finally {
      setIsProcessing(false);
    }
  };

  const handleBulkTag = async () => {
    if (!tagInput.trim()) return;

    const tags = tagInput.split(',').map(t => t.trim()).filter(Boolean);

    setIsProcessing(true);
    try {
      const result = await bulkTagDocuments(Array.from(selectedIds), tags);
      setTagInput('');
      setShowTagInput(false);
      logger.info('Bulk tag completed', { result });

      if (onRefresh) {
        onRefresh();
      }

      if (result.failed > 0) {
        logger.warn('Some documents failed to tag', { errors: result.errors });
      }
    } catch (error) {
      logger.error('Bulk tag failed', error, { count: selectedCount });
    } finally {
      setIsProcessing(false);
    }
  };

  const handleBulkExport = async () => {
    setIsProcessing(true);
    try {
      const blob = await bulkExportDocuments(Array.from(selectedIds), 'json');

      // Create download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `documents_export_${new Date().toISOString().split('T')[0]}.json`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      logger.info('Bulk export completed', { count: selectedCount });
    } catch (error) {
      logger.error('Bulk export failed', error, { count: selectedCount });
    } finally {
      setIsProcessing(false);
    }
  };

  if (documents.length === 0) return null;

  return (
    <>
      <div className="flex items-center gap-4 p-4 bg-muted/50 rounded-lg border border-border">
        <button
          onClick={toggleSelectAll}
          className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-background transition-colors"
          aria-label={allSelected ? 'Deselect all' : 'Select all'}
        >
          {allSelected ? (
            <CheckSquare className="w-5 h-5 text-primary" />
          ) : (
            <Square className="w-5 h-5 text-muted-foreground" />
          )}
          <span className="text-sm font-medium">
            {selectedCount > 0 ? `${selectedCount} selected` : 'Select all'}
          </span>
        </button>

        {selectedCount > 0 && (
          <div className="flex items-center gap-2 ml-auto">
            <button
              onClick={() => setShowTagInput(!showTagInput)}
              disabled={isProcessing}
              className="flex items-center gap-2 px-4 py-2 bg-background hover:bg-accent rounded-lg transition-colors disabled:opacity-50"
            >
              <Tag className="w-4 h-4" />
              <span className="text-sm font-medium">Tag</span>
            </button>

            <button
              onClick={handleBulkExport}
              disabled={isProcessing}
              className="flex items-center gap-2 px-4 py-2 bg-background hover:bg-accent rounded-lg transition-colors disabled:opacity-50"
            >
              <Download className="w-4 h-4" />
              <span className="text-sm font-medium">Export</span>
            </button>

            <button
              onClick={handleBulkDelete}
              disabled={isProcessing}
              className="flex items-center gap-2 px-4 py-2 bg-destructive/10 hover:bg-destructive/20 text-destructive rounded-lg transition-colors disabled:opacity-50"
            >
              <Trash2 className="w-4 h-4" />
              <span className="text-sm font-medium">Delete</span>
            </button>
          </div>
        )}
      </div>

      {showTagInput && selectedCount > 0 && (
        <div className="flex items-center gap-2 p-4 bg-background rounded-lg border border-border">
          <input
            type="text"
            value={tagInput}
            onChange={(e) => setTagInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleBulkTag()}
            placeholder="Enter tags (comma-separated)"
            className="flex-1 px-3 py-2 border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          />
          <button
            onClick={handleBulkTag}
            disabled={!tagInput.trim() || isProcessing}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 disabled:opacity-50"
          >
            Apply Tags
          </button>
          <button
            onClick={() => {
              setShowTagInput(false);
              setTagInput('');
            }}
            className="px-4 py-2 bg-muted text-foreground rounded-lg hover:bg-muted/80"
          >
            Cancel
          </button>
        </div>
      )}

      <ConfirmDialog />
    </>
  );
}
