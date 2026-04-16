'use client';

import React from 'react';
import Link from 'next/link';

export interface Tag {
  id: string;
  name: string;
  color?: string;
  document_count?: number;
  is_auto?: boolean;
}

interface Props {
  tags: Tag[];
  vaultId: string;
  onTagClick?: (tag: Tag) => void;
}

const TAG_COLORS = [
  'bg-blue-100 text-blue-700 hover:bg-blue-200',
  'bg-green-100 text-green-700 hover:bg-green-200',
  'bg-purple-100 text-purple-700 hover:bg-purple-200',
  'bg-orange-100 text-orange-700 hover:bg-orange-200',
  'bg-pink-100 text-pink-700 hover:bg-pink-200',
  'bg-cyan-100 text-cyan-700 hover:bg-cyan-200',
  'bg-amber-100 text-amber-700 hover:bg-amber-200',
  'bg-indigo-100 text-indigo-700 hover:bg-indigo-200',
];

function getColorForTag(name: string): string {
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  return TAG_COLORS[Math.abs(hash) % TAG_COLORS.length];
}

export function TagCloud({ tags, vaultId, onTagClick }: Props) {
  if (tags.length === 0) {
    return (
      <div className="text-center py-8">
        <p className="text-muted-foreground text-sm">No tags yet. Run auto-tagging to generate tags.</p>
      </div>
    );
  }

  const sortedTags = [...tags].sort(
    (a, b) => (b.document_count || 0) - (a.document_count || 0)
  );

  const maxCount = sortedTags[0]?.document_count || 1;
  const minCount = sortedTags[sortedTags.length - 1]?.document_count || 0;
  const range = Math.max(1, maxCount - minCount);

  const getFontSize = (count?: number) => {
    if (!count) return 'text-xs';
    const normalized = (count - minCount) / range;
    if (normalized > 0.75) return 'text-xl font-bold';
    if (normalized > 0.5) return 'text-lg font-semibold';
    if (normalized > 0.25) return 'text-base font-medium';
    return 'text-sm';
  };

  return (
    <div className="flex flex-wrap gap-2">
      {sortedTags.map((tag) => (
        <button
          key={tag.id}
          onClick={() => onTagClick?.(tag)}
          className={`
            inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm
            transition-[background-color,border-color,box-shadow,transform,opacity,color] hover:scale-105 cursor-pointer
            ${getColorForTag(tag.name)}
          `}
        >
          <span className={getFontSize(tag.document_count)}>{tag.name}</span>
          {tag.document_count !== undefined && (
            <span className="text-xs opacity-70">({tag.document_count})</span>
          )}
          {tag.is_auto && (
            <span className="w-1.5 h-1.5 rounded-full bg-current opacity-50" title="AI-generated" />
          )}
        </button>
      ))}
    </div>
  );
}

