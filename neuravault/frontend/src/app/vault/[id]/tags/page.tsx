'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useParams } from 'next/navigation';
import {
  Tag, Plus, X, Search, Loader2, Brain, Trash2, Edit2,
  Hash
} from 'lucide-react';
import { getVaultTags, createTag, deleteTag, autoGenerateTags } from '@/lib/api';
import PageWrapper from '@/components/PageWrapper';
import { logger } from '@/lib/logger';

interface TagItem {
  id: string;
  name: string;
  color?: string;
  document_count?: number;
  is_auto?: boolean;
}

export default function TagsPage() {
  const params = useParams();
  const vaultId = params.id as string;
  const [tags, setTags] = useState<TagItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTagName, setNewTagName] = useState('');
  const [newTagColor, setNewTagColor] = useState('#3b82f6');

  const loadTags = useCallback(async () => {
    try {
      setIsLoading(true);
      const tagList = await getVaultTags(vaultId);
      setTags(tagList);
    } catch (err) {
      logger.error('Failed to load tags', err, { vaultId });
    } finally {
      setIsLoading(false);
    }
  }, [vaultId]);

  useEffect(() => {
    if (vaultId) {
      void loadTags();
    }
  }, [loadTags, vaultId]);

  const handleAutoGenerate = async () => {
    try {
      setIsGenerating(true);
      await autoGenerateTags(vaultId);
      await loadTags();
    } catch (err) {
      logger.error('Failed to auto-generate tags', err, { vaultId });
    } finally {
      setIsGenerating(false);
    }
  };

  const handleCreateTag = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTagName.trim()) return;

    try {
      await createTag({
        vault_id: vaultId,
        name: newTagName,
        color: newTagColor,
      });
      setNewTagName('');
      setShowCreateModal(false);
      await loadTags();
    } catch (err) {
      logger.error('Failed to create tag', err, { vaultId, tagName: newTagName });
    }
  };

  const handleDeleteTag = async (tagId: string) => {
    if (!confirm('Are you sure you want to delete this tag?')) return;

    try {
      await deleteTag(tagId);
      await loadTags();
    } catch (err) {
      logger.error('Failed to delete tag', err, { vaultId, tagId });
    }
  };

  const filteredTags = tags.filter((tag) =>
    tag.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getColorClasses = (color: string = '#888888') => {
    const colorMap: Record<string, string> = {
      '#ef4444': 'bg-red-100 text-red-700 border-red-300',
      '#f97316': 'bg-orange-100 text-orange-700 border-orange-300',
      '#22c55e': 'bg-green-100 text-green-700 border-green-300',
      '#3b82f6': 'bg-blue-100 text-blue-700 border-blue-300',
      '#a855f7': 'bg-purple-100 text-purple-700 border-purple-300',
      '#ec4899': 'bg-pink-100 text-pink-700 border-pink-300',
      '#6b7280': 'bg-muted text-muted-foreground border-border',
    };
    return colorMap[color] || 'bg-muted text-muted-foreground border-border';
  };

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Tags"
      subtitle="Organize and manage your vault tags"
      actions={
        <div className="flex items-center gap-2">
          <button
            onClick={handleAutoGenerate}
            disabled={isGenerating}
            className="flex items-center gap-2 px-4 py-2 bg-purple-100 text-purple-700 rounded-lg hover:bg-purple-200 disabled:opacity-50 text-sm font-medium transition-colors"
          >
            <Brain className="w-4 h-4" />
            {isGenerating ? 'Generating...' : 'Auto-Generate'}
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 text-sm font-medium transition-colors"
          >
            <Plus className="w-4 h-4" />
            New Tag
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        {/* Toolbar */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="relative">
              <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search tagsâ€¦"
                className="pl-10 pr-4 py-2 bg-card border border-border rounded-lg text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary/60 focus-visible:ring-2 focus-visible:ring-primary/50 focus-visible:border-primary transition-colors"
              />
            </div>
            <span className="text-sm text-muted-foreground">
              {filteredTags.length} tag{filteredTags.length !== 1 ? 's' : ''}
            </span>
          </div>
        </div>

        {/* Tags Grid */}
        {isLoading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto" />
          </div>
        ) : filteredTags.length === 0 ? (
          <div className="text-center py-16 bg-card rounded-xl border border-border">
            <Tag className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-foreground mb-2">
              {searchTerm ? 'No matching tags' : 'No tags yet'}
            </h3>
            <p className="text-muted-foreground mb-4">
              {searchTerm
                ? 'Try a different search term'
                : 'Create your first tag or auto-generate from documents'}
            </p>
            {!searchTerm && (
              <div className="flex gap-3 justify-center">
                <button
                  onClick={handleAutoGenerate}
                  className="px-4 py-2 bg-purple-100 text-purple-700 rounded-lg hover:bg-purple-200 font-medium transition-colors"
                >
                  Auto-Generate
                </button>
                <button
                  onClick={() => setShowCreateModal(true)}
                  className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 font-medium transition-colors"
                >
                  Create Tag
                </button>
              </div>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredTags.map((tag) => (
              <div
                key={tag.id}
                className="card p-4 hover:border-primary/30 transition-[background-color,border-color,box-shadow,transform,opacity,color]"
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Hash
                      className="w-4 h-4"
                      style={{ color: tag.color || '#888888' }}
                    />
                    <span className="font-medium text-foreground">{tag.name}</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <button aria-label={`Edit tag ${tag.name}`} className="p-2.5 hover:bg-muted rounded transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                      <Edit2 className="w-4 h-4 text-muted-foreground" />
                    </button>
                    <button
                      onClick={() => handleDeleteTag(tag.id)}
                      aria-label={`Delete tag ${tag.name}`}
                      className="p-2.5 hover:bg-destructive/10 rounded transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                    >
                      <Trash2 className="w-4 h-4 text-muted-foreground hover:text-destructive" />
                    </button>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">
                    {tag.document_count || 0} documents
                  </span>
                  {tag.is_auto && (
                    <span className="text-xs px-2 py-0.5 bg-purple-100 text-purple-700 rounded-full">
                      Auto-generated
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Create Tag Modal */}
        {showCreateModal && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-card rounded-xl p-6 w-full max-w-md border border-border shadow-lg">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-bold text-foreground">Create New Tag</h2>
                <button
                  onClick={() => setShowCreateModal(false)}
                  aria-label="Close create tag dialog"
                  className="p-2.5 hover:bg-muted rounded-lg transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  <X className="w-5 h-5 text-muted-foreground" />
                </button>
              </div>
              <form onSubmit={handleCreateTag}>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-foreground mb-1">
                    Tag Name
                  </label>
                  <input
                    type="text"
                    value={newTagName}
                    onChange={(e) => setNewTagName(e.target.value)}
                    placeholder="e.g., Research, Important, Reviewâ€¦"
                    className="input"
                    autoFocus
                  />
                </div>
                <div className="mb-6">
                  <label className="block text-sm font-medium text-foreground mb-2">
                    Color
                  </label>
                  <div className="flex gap-2">
                    {['#ef4444', '#f97316', '#22c55e', '#3b82f6', '#a855f7', '#ec4899'].map(
                      (color) => (
                        <button
                          key={color}
                          type="button"
                          onClick={() => setNewTagColor(color)}
                          aria-label={`Choose ${color} tag color`}
                          className={`w-8 h-8 rounded-lg border-2 transition-[background-color,border-color,box-shadow,transform,opacity,color] ${
                            newTagColor === color
                              ? 'border-foreground scale-110'
                              : 'border-transparent hover:scale-105'
                          }`}
                          style={{ backgroundColor: color }}
                        />
                      )
                    )}
                  </div>
                </div>
                <div className="flex gap-3">
                  <button
                    type="button"
                    onClick={() => setShowCreateModal(false)}
                    className="flex-1 px-4 py-2 border border-border text-foreground rounded-lg hover:bg-muted transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!newTagName.trim()}
                    className="flex-1 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    Create
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </PageWrapper>
  );
}

