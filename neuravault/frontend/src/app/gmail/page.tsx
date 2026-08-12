'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { ThemeToggle } from '@/components/ThemeToggle';
import {
  Mail, Link2, RefreshCw, Upload, CheckCircle2, XCircle, Loader2,
  AlertCircle, ChevronRight, FileText, Tag, Calendar, ArrowLeft,
  Inbox, Send, Clock, Eye, EyeOff, Trash2, Check
} from 'lucide-react';
import {
  getAccessibleVaults, getCurrentUser, gmailGetAuthUrl, gmailGetStatus, gmailDisconnect, gmailFetchEmails,
  gmailIngestEmails, GmailEmail, GmailStatus
} from '@/lib/api';
import { useAppStore } from '@/lib/store';
import { logger } from '@/lib/logger';

export default function GmailIntegrationPage() {
  const router = useRouter();
  const [gmailStatus, setGmailStatus] = useState<GmailStatus>({ connected: false, email: null });
  const [emails, setEmails] = useState<GmailEmail[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isConnecting, setIsConnecting] = useState(false);
  const [isFetching, setIsFetching] = useState(false);
  const [isIngesting, setIsIngesting] = useState(false);
  const [selectedEmails, setSelectedEmails] = useState<Set<string>>(new Set());
  const [showPreview, setShowPreview] = useState<string | null>(null);
  const [vaultId, setVaultId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const loadEmails = useCallback(async () => {
    try {
      setIsFetching(true);
      const response = await gmailFetchEmails(20, 30);
      setEmails(response.emails || []);
    } catch (error) {
      logger.error('Failed to fetch emails', error);
      setFeedback({ type: 'error', message: 'Failed to fetch Gmail messages.' });
    } finally {
      setIsFetching(false);
    }
  }, []);

  const loadGmailStatus = useCallback(async () => {
    try {
      setIsLoading(true);
      const status = await gmailGetStatus();
      setGmailStatus(status);

      if (status.connected) {
        await loadEmails();
      }
    } catch (error) {
      logger.error('Failed to load Gmail status', error);
      setFeedback({ type: 'error', message: 'Failed to load Gmail status.' });
    } finally {
      setIsLoading(false);
    }
  }, [loadEmails]);

  useEffect(() => {
    const currentUser = getCurrentUser();
    if (!currentUser) {
      router.push('/login');
      return;
    }

    void (async () => {
      const vaults = await getAccessibleVaults().catch(() => []);
      if (vaults.length > 0) {
        setVaultId(vaults[0].vault_id);
      }
      await loadGmailStatus();
    })();
  }, [loadGmailStatus, router]);

  const handleConnect = async () => {
    try {
      setIsConnecting(true);
      const response = await gmailGetAuthUrl();
      window.location.href = response.authorization_url;
    } catch (error) {
      logger.error('Failed to connect Gmail', error);
      setFeedback({ type: 'error', message: 'Failed to connect Gmail. Please try again.' });
      setIsConnecting(false);
    }
  };

  const handleDisconnect = async () => {
    if (!confirm('Are you sure you want to disconnect your Gmail account?')) return;

    try {
      await gmailDisconnect();
      setGmailStatus({ connected: false, email: null });
      setEmails([]);
      setFeedback({ type: 'success', message: 'Gmail account disconnected.' });
    } catch (error) {
      logger.error('Failed to disconnect Gmail', error);
      setFeedback({ type: 'error', message: 'Failed to disconnect Gmail.' });
    }
  };

  const handleIngestSelected = async () => {
    if (!vaultId || selectedEmails.size === 0) return;

    try {
      setIsIngesting(true);
      const response = await gmailIngestEmails(
        vaultId,
        Array.from(selectedEmails)
      );
      setFeedback({
        type: 'success',
        message: `Imported ${response.documents_created} email${response.documents_created === 1 ? '' : 's'} into your vault.`,
      });
      setSelectedEmails(new Set());
      router.push(`/vault/${vaultId}/documents`);
    } catch (error) {
      logger.error('Failed to ingest emails', error, { vaultId, emailCount: selectedEmails.size });
      setFeedback({ type: 'error', message: 'Failed to import selected emails.' });
    } finally {
      setIsIngesting(false);
    }
  };

  const toggleEmailSelection = (gmailId: string) => {
    const newSelected = new Set(selectedEmails);
    if (newSelected.has(gmailId)) {
      newSelected.delete(gmailId);
    } else {
      newSelected.add(gmailId);
    }
    setSelectedEmails(newSelected);
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });
  };

  const user = getCurrentUser();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-10 h-10 animate-spin text-primary mx-auto mb-4" />
          <p className="text-muted-foreground">Loading Gmail integration...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="bg-card border-b border-border sticky top-0 z-30">
        <div className="px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <button
                onClick={() => router.back()}
                aria-label="Go back"
                className="p-2.5 hover:bg-muted rounded-lg transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
              <div className="flex items-center gap-2">
                <Mail className="w-6 h-6 text-red-500" />
                <h1 className="text-xl font-bold text-foreground">Gmail Integration</h1>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle variant="icon" />
              {gmailStatus.connected && (
                <button
                  onClick={handleDisconnect}
                  className="text-sm text-destructive hover:underline"
                >
                  Disconnect
                </button>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main id="main-content" role="main" className="p-4 sm:p-6 lg:p-8">
        <div className="max-w-6xl mx-auto space-y-6">
          {feedback && (
            <div
              aria-live="polite"
              className={`rounded-lg border px-4 py-3 text-sm ${
                feedback.type === 'success'
                  ? 'border-green-200 bg-green-50 text-green-800 dark:border-green-800 dark:bg-green-900/20 dark:text-green-300'
                  : 'border-red-200 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-900/20 dark:text-red-300'
              }`}
            >
              {feedback.message}
            </div>
          )}

          {/* Not Connected State */}
          {!gmailStatus.connected && (
            <div className="text-center py-16 bg-card rounded-xl border border-border">
              <div className="w-20 h-20 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center mx-auto mb-4">
                <Mail className="w-10 h-10 text-red-600" />
              </div>
              <h2 className="text-2xl font-bold text-foreground mb-2">Connect Your Gmail</h2>
              <p className="text-muted-foreground max-w-md mx-auto mb-6">
                Import emails from your Gmail account into your knowledge vault. We&apos;ll sync your emails and make them searchable.
              </p>
              <button
                onClick={handleConnect}
                disabled={isConnecting}
                className="inline-flex items-center gap-2 px-6 py-3 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors disabled:opacity-50"
              >
                {isConnecting ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Connecting...
                  </>
                ) : (
                  <>
                    <Link2 className="w-5 h-5" />
                    Connect Gmail Account
                  </>
                )}
              </button>
              <div className="mt-6 p-4 bg-muted/50 rounded-lg max-w-md mx-auto">
                <p className="text-sm text-muted-foreground">
                  <AlertCircle className="w-4 h-4 inline mr-2" />
                  We only read emails you select. Your data stays private.
                </p>
              </div>
            </div>
          )}

          {/* Connected State */}
          {gmailStatus.connected && (
            <>
              {/* Status Bar */}
              <div className="flex items-center justify-between p-4 bg-green-50 dark:bg-green-900/20 rounded-lg border border-green-200 dark:border-green-800">
                <div className="flex items-center gap-3">
                  <CheckCircle2 className="w-5 h-5 text-green-600" />
                  <div>
                    <p className="font-medium text-green-900 dark:text-green-300">Gmail Connected</p>
                    <p className="text-sm text-green-700 dark:text-green-400">{gmailStatus.email}</p>
                  </div>
                </div>
                <button
                  onClick={loadEmails}
                  disabled={isFetching}
                  className="flex items-center gap-2 px-3 py-1.5 bg-white dark:bg-green-900/50 text-green-700 dark:text-green-300 rounded border border-green-300 dark:border-green-700 hover:bg-green-100 dark:hover:bg-green-900/70 transition-colors disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
                  Refresh
                </button>
              </div>

              {/* Email List */}
              <div className="space-y-4">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Inbox className="w-5 h-5 text-muted-foreground" />
                    <h2 className="text-lg font-semibold text-foreground">Recent Emails</h2>
                    <span className="text-sm text-muted-foreground">({emails.length})</span>
                  </div>
                  {selectedEmails.size > 0 && (
                    <button
                      onClick={handleIngestSelected}
                      disabled={isIngesting || !vaultId}
                      className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50"
                    >
                      {isIngesting ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Importing...
                        </>
                      ) : (
                        <>
                          <Upload className="w-4 h-4" />
                          Import {selectedEmails.size} Selected
                        </>
                      )}
                    </button>
                  )}
                </div>

                {isFetching ? (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-primary" />
                  </div>
                ) : emails.length > 0 ? (
                  <div className="space-y-2">
                    {emails.map((email) => (
                      <div
                        key={email.gmail_id}
                        className={`bg-card rounded-lg border transition-[background-color,border-color,box-shadow,transform,opacity,color] ${
                          selectedEmails.has(email.gmail_id)
                            ? 'border-primary bg-primary/5'
                            : 'border-border hover:border-primary/30'
                        }`}
                      >
                        <div className="p-4 flex items-start gap-3">
                          <button
                            onClick={() => toggleEmailSelection(email.gmail_id)}
                            aria-label={
                              selectedEmails.has(email.gmail_id)
                                ? `Deselect email ${email.subject || '(No Subject)'}`
                                : `Select email ${email.subject || '(No Subject)'}`
                            }
                            aria-pressed={selectedEmails.has(email.gmail_id)}
                            className={`flex-shrink-0 w-5 h-5 rounded border-2 flex items-center justify-center transition-[background-color,border-color,box-shadow,transform,opacity,color] ${
                              selectedEmails.has(email.gmail_id)
                                ? 'bg-primary border-primary'
                                : 'border-border hover:border-primary'
                            }`}
                          >
                            {selectedEmails.has(email.gmail_id) && (
                              <Check className="w-3 h-3 text-primary-foreground" />
                            )}
                          </button>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center justify-between gap-2 mb-1">
                              <h3 className="font-medium text-foreground truncate">
                                {email.subject || '(No Subject)'}
                              </h3>
                              <span className="text-xs text-muted-foreground flex-shrink-0">
                                {formatDate(email.date)}
                              </span>
                            </div>
                            <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
                              <span className="font-medium">From: {email.from}</span>
                              <span>|</span>
                              <span>To: {email.to}</span>
                            </div>
                            <p className="text-sm text-muted-foreground line-clamp-2">
                              {email.snippet}
                            </p>
                            <div className="flex items-center gap-2 mt-2">
                              {email.label_ids?.map((label) => (
                                <span
                                  key={label}
                                  className="px-2 py-0.5 bg-muted text-xs text-muted-foreground rounded"
                                >
                                  {label}
                                </span>
                              ))}
                            </div>
                          </div>
                          <button
                            onClick={() => setShowPreview(showPreview === email.gmail_id ? null : email.gmail_id)}
                            aria-label={
                              showPreview === email.gmail_id
                                ? `Hide preview for ${email.subject || '(No Subject)'}`
                                : `Show preview for ${email.subject || '(No Subject)'}`
                            }
                            aria-pressed={showPreview === email.gmail_id}
                            className="p-2.5 hover:bg-muted rounded transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                          >
                            {showPreview === email.gmail_id ? (
                              <EyeOff className="w-4 h-4 text-muted-foreground" />
                            ) : (
                              <Eye className="w-4 h-4 text-muted-foreground" />
                            )}
                          </button>
                        </div>
                        {showPreview === email.gmail_id && (
                          <div className="px-4 pb-4 border-t border-border pt-4 mt-2">
                            <div className="p-4 bg-muted/50 rounded-lg">
                              <p className="text-sm text-foreground whitespace-pre-wrap">
                                {email.body || email.snippet}
                              </p>
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-12 bg-card rounded-xl border border-border">
                    <Inbox className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-foreground mb-2">No Emails Found</h3>
                    <p className="text-muted-foreground">
                      We couldn&apos;t find any emails in the last 30 days
                    </p>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
