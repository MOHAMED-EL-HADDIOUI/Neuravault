'use client';

import React, { useState, useCallback } from 'react';
import { useParams } from 'next/navigation';
import { RefreshCw, Download, ZoomIn, ZoomOut, Info } from 'lucide-react';
import { KnowledgeGraph } from '@/components/KnowledgeGraph';
import PageWrapper from '@/components/PageWrapper';

export default function VaultGraphPage() {
  const params = useParams();
  const vaultId = params.id as string;
  const [viewMode, setViewMode] = useState<'full' | 'clusters'>('full');
  const [rebuildKey, setRebuildKey] = useState(0);

  const handleRebuild = useCallback(() => {
    setRebuildKey((k) => k + 1);
  }, []);

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Knowledge Graph"
      subtitle="Interactive visualization of connections between your documents"
      fullWidth
      actions={
        <div className="flex items-center gap-2">
          <div className="flex items-center bg-card border border-border rounded-lg overflow-hidden">
            <button
              onClick={() => setViewMode('full')}
              className={`px-3 py-1.5 text-sm transition-colors ${
                viewMode === 'full' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-muted'
              }`}
            >
              All Nodes
            </button>
            <button
              onClick={() => setViewMode('clusters')}
              className={`px-3 py-1.5 text-sm transition-colors ${
                viewMode === 'clusters' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-muted'
              }`}
            >
              By Cluster
            </button>
          </div>
          <button
            onClick={handleRebuild}
            className="flex items-center gap-2 px-3 py-1.5 bg-card border border-border rounded-lg text-sm hover:bg-muted transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Rebuild
          </button>
          <button className="flex items-center gap-2 px-3 py-1.5 bg-card border border-border rounded-lg text-sm hover:bg-muted transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        <div key={rebuildKey} className="bg-card rounded-xl border border-border overflow-hidden">
          <KnowledgeGraph
            vaultId={vaultId}
            width={1200}
            height={700}
          />
        </div>

        <div className="p-4 bg-primary/5 rounded-lg border border-primary/20">
          <div className="flex items-center gap-2 mb-2">
            <Info className="w-4 h-4 text-primary" />
            <h3 className="font-medium text-foreground">How to use the graph</h3>
          </div>
          <ul className="text-sm text-muted-foreground space-y-1 ml-6 list-disc">
            <li>Click and drag nodes to rearrange the graph</li>
            <li>Scroll to zoom in/out</li>
            <li>Hover over nodes to see document details</li>
            <li>Click a node to open the document</li>
            <li>Edge thickness indicates similarity strength</li>
          </ul>
        </div>
      </div>
    </PageWrapper>
  );
}
