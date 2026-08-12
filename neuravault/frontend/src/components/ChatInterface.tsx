'use client';

import React, { useState, useRef, useEffect } from 'react';
import { sendMessage, createChatSession } from '@/lib/api';
import { Send, Bot, User, Quote, Sparkles, RefreshCw, Copy, Check, ThumbsUp, ThumbsDown, AlertCircle } from 'lucide-react';
import { useTheme } from '@/lib/theme';
import { logger } from '@/lib/logger';
import { useSuccessToast, useErrorToast } from './Toast';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
  created_at: string;
  isStreaming?: boolean;
}

interface Props {
  vaultId: string;
}

export function ChatInterface({ vaultId }: Props) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [feedbackId, setFeedbackId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const showSuccess = useSuccessToast();
  const showError = useErrorToast();

  const initSession = async () => {
    setSessionError(null);
    try {
      const session = await createChatSession(vaultId);
      setSessionId(session.session_id);
    } catch (error) {
      logger.error('Failed to create chat session', error, { vaultId });
      const errorMsg = 'Failed to start chat session. Please try again.';
      setSessionError(errorMsg);
      showError('Chat unavailable', errorMsg);
    }
  };

  useEffect(() => {
    initSession();
  }, [vaultId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleCopy = async (content: string, id: string) => {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
      showSuccess('Copied!', 'Message copied to clipboard');
    } catch (error) {
      logger.error('Failed to copy message', error);
      showError('Copy failed', 'Unable to copy to clipboard');
    }
  };

  const handleFeedback = (messageId: string, type: 'up' | 'down') => {
    setFeedbackId(`${messageId}-${type}`);
    logger.info('Chat feedback', undefined, { messageId, type, sessionId });
    showSuccess('Feedback received', 'Thank you for your feedback!');
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !sessionId || sessionError) return;

    const userMessage = input;
    setInput('');
    setIsLoading(true);

    const userMsgId = `user-${Date.now()}`;
    const assistantMsgId = `assistant-${Date.now()}`;
    const newUserMessage: Message = {
      id: userMsgId,
      role: 'user',
      content: userMessage,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, newUserMessage]);

    const streamingMessage: Message = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      sources: [],
      created_at: new Date().toISOString(),
      isStreaming: true,
    };
    setMessages((prev) => [...prev, streamingMessage]);

    try {
      await sendMessage(
        sessionId,
        userMessage,
        true,
        (chunk) => {
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === assistantMsgId
                ? { ...msg, content: chunk, isStreaming: false }
                : msg
            )
          );
        }
      );
    } catch (error) {
      logger.error('Failed to send message', error, { sessionId });
      const errorMsg = 'Sorry, I encountered an error processing your request.';
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantMsgId
            ? { ...msg, content: errorMsg, isStreaming: false }
            : msg
        )
      );
      showError('Message failed', 'Unable to send your message. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend(e as any);
    }
  };

  return (
    <div className="flex flex-col min-h-[400px] max-h-[80vh] md:max-h-[600px] bg-background">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6 scrollbar-thin">
        {messages.length === 0 && (
          <div className="text-center py-16">
            <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-primary-100 to-primary-200 dark:from-primary-900/30 dark:to-primary-800/30 flex items-center justify-center mx-auto mb-6">
              <Sparkles className="w-10 h-10 text-primary-600 dark:text-primary-400" />
            </div>
            <h3 className="text-xl font-semibold text-foreground mb-3">
              Welcome to your AI Assistant
            </h3>
            <p className="text-muted-foreground max-w-md mx-auto mb-8 leading-relaxed">
              Ask anything about your knowledge vault. I&apos;ll search through your documents and provide answers with citations.
            </p>
            <div className="flex flex-wrap justify-center gap-2">
              {['What are my recent documents?', 'Summarize my research notes', 'Find connections between topics'].map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => setInput(suggestion)}
                  className="px-4 py-2 bg-muted text-foreground rounded-full text-sm font-medium hover:bg-accent transition-colors"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {sessionError && (
          <div className="text-center py-16">
            <div className="w-20 h-20 rounded-2xl bg-destructive/10 flex items-center justify-center mx-auto mb-6">
              <AlertCircle className="w-10 h-10 text-destructive" />
            </div>
            <h3 className="text-xl font-semibold text-foreground mb-3">
              Connection Error
            </h3>
            <p className="text-muted-foreground max-w-md mx-auto mb-6 leading-relaxed">
              {sessionError}
            </p>
            <button
              onClick={initSession}
              className="px-6 py-2.5 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 transition-colors font-medium inline-flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              Retry
            </button>
          </div>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`group flex items-start gap-4 ${
              message.role === 'user' ? 'flex-row-reverse' : ''
            }`}
          >
            <div
              className={`w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 shadow-sm ${
                message.role === 'user'
                  ? 'bg-gradient-to-br from-primary-500 to-primary-600 text-white'
                  : 'bg-gradient-to-br from-emerald-500 to-teal-600 text-white'
              }`}
            >
              {message.role === 'user' ? <User className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
            </div>
            <div className="flex-1 max-w-3xl">
              <div
                className={`p-4 rounded-2xl ${
                  message.role === 'user'
                    ? 'bg-primary text-primary-foreground rounded-br-md'
                    : 'bg-muted text-foreground rounded-bl-md'
                }`}
              >
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
                {message.isStreaming && (
                  <span className="inline-flex gap-1 ml-1">
                    <span className="w-1.5 h-1.5 bg-current rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="w-1.5 h-1.5 bg-current rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="w-1.5 h-1.5 bg-current rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </span>
                )}
              </div>

              {/* Message Actions */}
              {message.role === 'assistant' && !message.isStreaming && (
                <div className="flex items-center gap-2 mt-2 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={() => handleCopy(message.content, message.id)}
                    aria-label="Copy assistant message"
                    className="p-2.5 text-muted-foreground hover:text-foreground hover:bg-muted rounded transition-colors"
                    title="Copy message"
                  >
                    {copiedId === message.id ? <Check className="w-4 h-4 text-success" /> : <Copy className="w-4 h-4" />}
                  </button>
                  <button
                    onClick={() => handleFeedback(message.id, 'up')}
                    aria-label="Mark assistant message as helpful"
                    className={`p-2.5 rounded transition-colors ${
                      feedbackId === `${message.id}-up`
                        ? 'text-success bg-success/10'
                        : 'text-muted-foreground hover:text-foreground hover:bg-muted'
                    }`}
                    title="Helpful"
                  >
                    <ThumbsUp className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleFeedback(message.id, 'down')}
                    aria-label="Mark assistant message as not helpful"
                    className={`p-2.5 rounded transition-colors ${
                      feedbackId === `${message.id}-down`
                        ? 'text-destructive bg-destructive/10'
                        : 'text-muted-foreground hover:text-foreground hover:bg-muted'
                    }`}
                    title="Not helpful"
                  >
                    <ThumbsDown className="w-4 h-4" />
                  </button>
                </div>
              )}

              {/* Sources */}
              {message.sources && message.sources.length > 0 && (
                <div className="mt-3 p-3 bg-card rounded-lg border border-border">
                  <div className="text-xs font-medium text-muted-foreground mb-2 flex items-center gap-1">
                    <Quote className="w-3 h-3" />
                    Sources
                  </div>
                  <div className="space-y-2">
                    {message.sources.map((source, i) => (
                      <div
                        key={i}
                        className="text-xs text-muted-foreground bg-muted p-2.5 rounded-lg border border-border hover:border-primary/30 transition-colors cursor-pointer"
                      >
                        <div className="font-medium text-foreground mb-1 flex items-center gap-1">
                          <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                          {source.document_title || 'Untitled'}
                        </div>
                        <p className="line-clamp-2">{source.excerpt}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex items-start gap-4">
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-emerald-500 to-teal-600 text-white flex items-center justify-center shadow-sm">
              <Bot className="w-5 h-5" />
            </div>
            <div className="bg-muted p-4 rounded-2xl rounded-bl-md">
              <div className="flex gap-1.5">
                <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSend} className="p-4 border-t border-border bg-muted/30">
        <div className="flex items-end gap-2 max-w-4xl mx-auto">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your vault..."
              aria-label="Type your message"
              rows={1}
              disabled={!!sessionError}
              className="w-full px-4 py-3 pr-10 border border-border rounded-xl bg-background focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary/60 focus-visible:ring-2 focus-visible:ring-primary focus-visible:border-transparent resize-none min-h-[48px] max-h-48 md:max-h-32 placeholder:text-muted-foreground transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ overflow: 'auto' }}
            />
            <div className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-muted-foreground pointer-events-none">
              {input.length > 0 && (
                <span className="hidden sm:inline">Enter to send</span>
              )}
            </div>
          </div>
          <button
            type="submit"
            disabled={!input.trim() || isLoading || !!sessionError}
            className="px-4 py-3 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-[background-color,box-shadow] shadow-sm hover:shadow-md flex items-center gap-2"
          >
            <Send className="w-5 h-5" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </div>
      </form>
    </div>
  );
}
