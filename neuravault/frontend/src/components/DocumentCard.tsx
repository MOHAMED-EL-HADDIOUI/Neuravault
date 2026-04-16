'use client';

import React, { useState } from 'react';
import { Document } from '@/lib/api';
import {
  FileText, Link, Image, Music, Video, Mail, FileType,
  MoreVertical, Trash2, Download, Eye, Clock, CheckCircle2,
  AlertCircle, Loader2
} from 'lucide-react';

interface Props {
  document: Document;
  onClick?: () => void;
  onDelete?: () => void;
}

const sourceTypeIcons = {
  pdf: FileText,
  docx: FileText,
  txt: FileText,
  md: FileText,
  url: Link,
  email: Mail,
  audio: Music,
  video: Video,
  image: Image,
  note: FileType,
};

const sourceTypeConfig = {
  pdf: { color: 'bg-red-50 text-red-600 border-red-100 dark:bg-red-900/20 dark:text-red-400 dark:border-red-800', label: 'PDF' },
  docx: { color: 'bg-blue-50 text-blue-600 border-blue-100 dark:bg-blue-900/20 dark:text-blue-400 dark:border-blue-800', label: 'Word' },
  txt: { color: 'bg-muted text-muted-foreground border-border', label: 'Text' },
  md: { color: 'bg-purple-50 text-purple-600 border-purple-100 dark:bg-purple-900/20 dark:text-purple-400 dark:border-purple-800', label: 'Markdown' },
  url: { color: 'bg-green-50 text-green-600 border-green-100 dark:bg-green-900/20 dark:text-green-400 dark:border-green-800', label: 'Link' },
  email: { color: 'bg-yellow-50 text-yellow-600 border-yellow-100 dark:bg-yellow-900/20 dark:text-yellow-400 dark:border-yellow-800', label: 'Email' },
  audio: { color: 'bg-pink-50 text-pink-600 border-pink-100 dark:bg-pink-900/20 dark:text-pink-400 dark:border-pink-800', label: 'Audio' },
  video: { color: 'bg-indigo-50 text-indigo-600 border-indigo-100 dark:bg-indigo-900/20 dark:text-indigo-400 dark:border-indigo-800', label: 'Video' },
  image: { color: 'bg-orange-50 text-orange-600 border-orange-100 dark:bg-orange-900/20 dark:text-orange-400 dark:border-orange-800', label: 'Image' },
  note: { color: 'bg-teal-50 text-teal-600 border-teal-100 dark:bg-teal-900/20 dark:text-teal-400 dark:border-teal-800', label: 'Note' },
};

const statusConfig = {
  ready: { icon: CheckCircle2, color: 'bg-green-50 text-green-700 border-green-100 dark:bg-green-900/30 dark:text-green-400 dark:border-green-800', label: 'Ready' },
  processing: { icon: Loader2, color: 'bg-amber-50 text-amber-700 border-amber-100 dark:bg-amber-900/30 dark:text-amber-400 dark:border-amber-800', label: 'Processing' },
  pending: { icon: Clock, color: 'bg-muted text-muted-foreground border-border', label: 'Pending' },
  failed: { icon: AlertCircle, color: 'bg-red-50 text-red-700 border-red-100 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800', label: 'Failed' },
};

export function DocumentCard({ document, onClick, onDelete }: Props) {
  const [showMenu, setShowMenu] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  const Icon = sourceTypeIcons[document.source_type as keyof typeof sourceTypeIcons] || FileText;
  const config = sourceTypeConfig[document.source_type as keyof typeof sourceTypeConfig] || {
    color: 'bg-muted text-muted-foreground border-border',
    label: document.source_type
  };

  const status = statusConfig[document.status as keyof typeof statusConfig] || statusConfig.pending;
  const StatusIcon = status.icon;

  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm('Are you sure you want to delete this document?')) {
      onDelete?.();
    }
    setShowMenu(false);
  };

  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => {
        setIsHovered(false);
        setShowMenu(false);
      }}
      className={`group relative bg-card rounded-xl border transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-200 cursor-pointer overflow-hidden ${
        isHovered
          ? 'border-primary/30 shadow-lg shadow-primary/5 -translate-y-1'
          : 'border-border shadow-sm'
      }`}
    >
      {/* Menu Button */}
      <div className={`absolute top-3 right-3 transition-opacity ${isHovered ? 'opacity-100' : 'opacity-0'}`}>
        <div className="relative">
          <button
            onClick={(e) => {
              e.stopPropagation();
              setShowMenu(!showMenu);
            }}
            aria-label="Open document actions"
            className="p-2 bg-card border border-border rounded-lg shadow-sm hover:bg-muted transition-colors"
          >
            <MoreVertical className="w-4 h-4 text-foreground" />
          </button>
          {showMenu && (
            <div className="absolute right-0 top-full mt-2 w-40 bg-card rounded-lg border border-border shadow-lg py-1 z-20">
              <button
                onClick={(e) => e.stopPropagation()}
                className="w-full px-4 py-2 text-left text-sm text-foreground hover:bg-muted flex items-center gap-2"
              >
                <Eye className="w-4 h-4" />
                View
              </button>
              <button
                onClick={(e) => e.stopPropagation()}
                className="w-full px-4 py-2 text-left text-sm text-foreground hover:bg-muted flex items-center gap-2"
              >
                <Download className="w-4 h-4" />
                Download
              </button>
              <div className="border-t border-border my-1" />
              <button
                onClick={handleDelete}
                className="w-full px-4 py-2 text-left text-sm text-destructive hover:bg-destructive/10 flex items-center gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Delete
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="p-5">
        {/* Header */}
        <div className="flex items-start gap-3 mb-4 pr-8">
          <div className={`w-10 h-10 rounded-lg ${config.color} border flex items-center justify-center flex-shrink-0`}>
            <Icon className="w-5 h-5" />
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-foreground mb-1 line-clamp-2 leading-tight">
              {document.title || 'Untitled'}
            </h3>
            <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${config.color}`}>
              {config.label}
            </span>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between pt-4 border-t border-border">
          <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${status.color}`}>
            <StatusIcon className={`w-3.5 h-3.5 ${document.status === 'processing' ? 'animate-spin' : ''}`} />
            {status.label}
          </div>
          <span className="text-xs text-muted-foreground">
            {new Date(document.created_at).toLocaleDateString('en-US', {
              month: 'short', day: 'numeric', year: 'numeric'
            })}
          </span>
        </div>
      </div>

      {/* Hover Effect */}
      <div className="absolute inset-0 border-2 border-transparent group-hover:border-primary/20 rounded-xl pointer-events-none transition-colors" />
    </div>
  );
}

