'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { MessageSquare } from 'lucide-react';
import { ChatInterface } from '@/components/ChatInterface';
import PageWrapper from '@/components/PageWrapper';

export default function VaultChatPage() {
  const params = useParams();
  const vaultId = params.id as string;

  return (
    <PageWrapper
      vaultId={vaultId}
      title="RAG Chat"
      subtitle="Ask questions about your vault. Every answer is grounded in your documents with citations."
    >
      <div className="max-w-4xl mx-auto space-y-6">
        <ChatInterface vaultId={vaultId} />

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-8">
          <div className="p-4 bg-card rounded-xl border border-border">
            <h3 className="font-medium text-foreground mb-2 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-primary" />
              Contextual Answers
            </h3>
            <p className="text-sm text-muted-foreground">
              Responses are grounded in your actual documents, not general knowledge.
            </p>
          </div>
          <div className="p-4 bg-card rounded-xl border border-border">
            <h3 className="font-medium text-foreground mb-2 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-green-500" />
              Source Citations
            </h3>
            <p className="text-sm text-muted-foreground">
              Every answer includes citations linking back to specific documents.
            </p>
          </div>
          <div className="p-4 bg-card rounded-xl border border-border">
            <h3 className="font-medium text-foreground mb-2 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-purple-500" />
              Multi-turn Memory
            </h3>
            <p className="text-sm text-muted-foreground">
              The conversation maintains context across multiple questions.
            </p>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}
