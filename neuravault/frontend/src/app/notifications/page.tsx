'use client';

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ThemeToggle } from '@/components/ThemeToggle';
import {
  getAccessibleVaults,
  getContradictions,
  getCurrentUser,
  getDigestPreview,
  getNotifications as getVaultNotifications,
  getTopicTimeline,
} from '@/lib/api';
import {
  Bell,
  AlertTriangle,
  Clock,
  TrendingUp,
  Tag,
  FileText,
  Users,
  Mail,
  Loader2,
  Check,
  Trash2,
  ArrowLeft,
  ChevronRight,
  AlertCircle,
} from 'lucide-react';
import { logger } from '@/lib/logger';

type NotificationType =
  | 'contradiction'
  | 'topic_shift'
  | 'tag_suggestion'
  | 'document_processed'
  | 'collaboration'
  | 'email_digest'
  | 'reminder';

interface NotificationItem {
  id: string;
  type: NotificationType;
  title: string;
  message: string;
  vault_id?: string;
  vault_name?: string;
  document_id?: string;
  severity: 'high' | 'medium' | 'low';
  read: boolean;
  created_at: string;
  action_url?: string;
}

const READ_STORAGE_KEY = 'notifications:read';
const DELETED_STORAGE_KEY = 'notifications:deleted';

function loadStoredIds(storageKey: string): Set<string> {
  if (typeof window === 'undefined') {
    return new Set();
  }

  try {
    const stored = localStorage.getItem(storageKey);
    if (!stored) {
      return new Set();
    }
    return new Set(JSON.parse(stored) as string[]);
  } catch {
    return new Set();
  }
}

function saveStoredIds(storageKey: string, values: Set<string>): void {
  if (typeof window === 'undefined') {
    return;
  }
  localStorage.setItem(storageKey, JSON.stringify(Array.from(values)));
}

function priorityToSeverity(priority?: number): 'high' | 'medium' | 'low' {
  if ((priority || 0) >= 0.8) return 'high';
  if ((priority || 0) >= 0.5) return 'medium';
  return 'low';
}

function createNotificationId(parts: Array<string | undefined>): string {
  return parts.filter(Boolean).join(':');
}

export default function NotificationsPage() {
  const router = useRouter();
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [filter, setFilter] = useState<'all' | 'unread' | 'read'>('all');
  const [selectedType, setSelectedType] = useState<string>('all');

  const loadNotifications = useCallback(async () => {
    try {
      setIsLoading(true);
      setLoadError(null);

      const vaults = await getAccessibleVaults();
      const readIds = loadStoredIds(READ_STORAGE_KEY);
      const deletedIds = loadStoredIds(DELETED_STORAGE_KEY);

      const notificationGroups = await Promise.all(
        vaults.map(async (vault) => {
          const items: NotificationItem[] = [];
          const [vaultNotifications, contradictions, timeline, digest] =
            await Promise.allSettled([
              getVaultNotifications(vault.vault_id, 10),
              getContradictions(vault.vault_id),
              getTopicTimeline(vault.vault_id, 4),
              getDigestPreview(vault.vault_id, 7),
            ]);

          if (vaultNotifications.status === 'fulfilled') {
            for (const item of vaultNotifications.value.notifications || []) {
              const id = createNotificationId([
                'vault',
                vault.vault_id,
                item.type,
                item.document_id,
                item.title,
              ]);

              items.push({
                id,
                type:
                  item.type === 'alert'
                    ? 'document_processed'
                    : item.type === 'suggestion'
                      ? 'tag_suggestion'
                      : 'reminder',
                title: item.title,
                message: item.message,
                vault_id: vault.vault_id,
                vault_name: vault.vault_name,
                document_id: item.document_id,
                severity: priorityToSeverity(item.priority),
                read: readIds.has(id),
                created_at: item.created_at || new Date().toISOString(),
                action_url: item.action_url,
              });
            }
          }

          if (
            contradictions.status === 'fulfilled' &&
            contradictions.value.total > 0
          ) {
            const count = contradictions.value.total;
            const id = createNotificationId([
              'vault',
              vault.vault_id,
              'contradictions',
              String(count),
            ]);

            items.push({
              id,
              type: 'contradiction',
              title: count === 1 ? 'Potential Contradiction Found' : 'Potential Contradictions Found',
              message:
                count === 1
                  ? `Neuravault found a possible contradiction in ${vault.vault_name}.`
                  : `Neuravault found ${count} possible contradictions in ${vault.vault_name}.`,
              vault_id: vault.vault_id,
              vault_name: vault.vault_name,
              severity: 'high',
              read: readIds.has(id),
              created_at: new Date().toISOString(),
              action_url: `/vault/${vault.vault_id}/contradictions`,
            });
          }

          if (
            timeline.status === 'fulfilled' &&
            timeline.value.topic_shifts &&
            timeline.value.topic_shifts.length > 0
          ) {
            const latestShift =
              timeline.value.topic_shifts[timeline.value.topic_shifts.length - 1];
            const topicSummary = latestShift.emerging_topics
              .slice(0, 2)
              .join(', ');
            const id = createNotificationId([
              'vault',
              vault.vault_id,
              'topic-shift',
              latestShift.from_period,
              latestShift.to_period,
            ]);

            items.push({
              id,
              type: 'topic_shift',
              title: 'Topic Shift Detected',
              message: topicSummary
                ? `New themes are emerging in ${vault.vault_name}: ${topicSummary}.`
                : `Knowledge trends shifted in ${vault.vault_name}.`,
              vault_id: vault.vault_id,
              vault_name: vault.vault_name,
              severity: 'medium',
              read: readIds.has(id),
              created_at: new Date().toISOString(),
              action_url: `/vault/${vault.vault_id}/timeline`,
            });
          }

          if (
            digest.status === 'fulfilled' &&
            (digest.value.total_documents || 0) > 0
          ) {
            const id = createNotificationId([
              'vault',
              vault.vault_id,
              'digest',
              String(digest.value.period_days),
              String(digest.value.total_documents),
            ]);

            items.push({
              id,
              type: 'email_digest',
              title: 'Weekly Digest Ready',
              message: `You added ${digest.value.total_documents} documents and ${digest.value.total_words} words in ${vault.vault_name}.`,
              vault_id: vault.vault_id,
              vault_name: vault.vault_name,
              severity: 'low',
              read: readIds.has(id),
              created_at: new Date().toISOString(),
              action_url: `/vault/${vault.vault_id}`,
            });
          }

          if (!vault.is_owner && vault.role) {
            const id = createNotificationId([
              'vault',
              vault.vault_id,
              'collaboration',
              vault.role,
            ]);

            items.push({
              id,
              type: 'collaboration',
              title: 'Shared Vault Access',
              message: `You have ${vault.role} access to ${vault.vault_name}.`,
              vault_id: vault.vault_id,
              vault_name: vault.vault_name,
              severity: 'low',
              read: readIds.has(id),
              created_at: new Date().toISOString(),
              action_url: `/vault/${vault.vault_id}/team`,
            });
          }

          return items;
        })
      );

      const merged = notificationGroups
        .flat()
        .filter((item) => !deletedIds.has(item.id))
        .sort(
          (left, right) =>
            new Date(right.created_at).getTime() - new Date(left.created_at).getTime()
        );

      setNotifications(merged);
    } catch (error) {
      logger.error('Failed to load notifications', error);
      setLoadError('Failed to load notifications. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!getCurrentUser()) {
      router.push('/login');
      return;
    }
    void loadNotifications();
  }, [loadNotifications, router]);

  const markAsRead = (id: string) => {
    const nextReadIds = loadStoredIds(READ_STORAGE_KEY);
    nextReadIds.add(id);
    saveStoredIds(READ_STORAGE_KEY, nextReadIds);
    setNotifications((prev) =>
      prev.map((notification) =>
        notification.id === id ? { ...notification, read: true } : notification
      )
    );
  };

  const markAllAsRead = () => {
    const nextReadIds = new Set(loadStoredIds(READ_STORAGE_KEY));
    notifications.forEach((notification) => nextReadIds.add(notification.id));
    saveStoredIds(READ_STORAGE_KEY, nextReadIds);
    setNotifications((prev) =>
      prev.map((notification) => ({ ...notification, read: true }))
    );
  };

  const deleteNotification = (id: string) => {
    const nextDeletedIds = loadStoredIds(DELETED_STORAGE_KEY);
    nextDeletedIds.add(id);
    saveStoredIds(DELETED_STORAGE_KEY, nextDeletedIds);
    setNotifications((prev) => prev.filter((notification) => notification.id !== id));
  };

  const filteredNotifications = useMemo(
    () =>
      notifications
        .filter((notification) => {
          if (filter === 'unread') return !notification.read;
          if (filter === 'read') return notification.read;
          return true;
        })
        .filter((notification) => {
          if (selectedType === 'all') return true;
          return notification.type === selectedType;
        }),
    [filter, notifications, selectedType]
  );

  const unreadCount = notifications.filter((notification) => !notification.read).length;

  const getNotificationIcon = (type: NotificationType, severity: string) => {
    switch (type) {
      case 'contradiction':
        return (
          <AlertTriangle
            className={`h-5 w-5 ${severity === 'high' ? 'text-red-500' : 'text-orange-500'}`}
          />
        );
      case 'topic_shift':
        return <TrendingUp className="h-5 w-5 text-blue-500" />;
      case 'tag_suggestion':
        return <Tag className="h-5 w-5 text-purple-500" />;
      case 'document_processed':
        return <FileText className="h-5 w-5 text-green-500" />;
      case 'collaboration':
        return <Users className="h-5 w-5 text-cyan-500" />;
      case 'email_digest':
        return <Mail className="h-5 w-5 text-indigo-500" />;
      case 'reminder':
        return <Clock className="h-5 w-5 text-yellow-500" />;
      default:
        return <Bell className="h-5 w-5 text-muted-foreground" />;
    }
  };

  const getNotificationBg = (type: NotificationType, severity: string) => {
    if (type === 'contradiction' && severity === 'high') {
      return 'bg-red-50 dark:bg-red-900/20';
    }
    if (type === 'contradiction') {
      return 'bg-orange-50 dark:bg-orange-900/20';
    }
    return 'bg-card';
  };

  const formatRelativeTime = (dateStr: string) => {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="text-center">
          <Loader2 className="mx-auto mb-4 h-10 w-10 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading notifications...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-30 border-b border-border bg-card">
        <div className="px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <button
                onClick={() => router.back()}
                aria-label="Go back"
                className="rounded-lg p-2.5 transition-colors hover:bg-muted focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                <ArrowLeft className="h-5 w-5" />
              </button>
              <div className="flex items-center gap-2">
                <Bell className="h-6 w-6 text-primary" />
                <h1 className="text-xl font-bold text-foreground">Notifications</h1>
                {unreadCount > 0 && (
                  <span className="rounded-full bg-primary px-2 py-0.5 text-xs font-bold text-primary-foreground">
                    {unreadCount}
                  </span>
                )}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle variant="icon" />
              <button
                onClick={markAllAsRead}
                disabled={unreadCount === 0}
                className="flex items-center gap-2 rounded-lg border border-border px-3 py-1.5 text-sm transition-colors hover:bg-muted disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Check className="h-4 w-4" />
                Mark all read
              </button>
            </div>
          </div>
        </div>
      </header>

      <main id="main-content" role="main" className="p-4 sm:p-6 lg:p-8">
        <div className="mx-auto max-w-4xl space-y-6">
          {loadError && (
            <div
              aria-live="polite"
              className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
            >
              {loadError}
            </div>
          )}

          <div className="flex flex-col gap-4 sm:flex-row">
            <div className="flex flex-1 items-center gap-2">
              <div className="flex flex-1 items-center overflow-hidden rounded-lg border border-border bg-card">
                {(['all', 'unread', 'read'] as const).map((item) => (
                  <button
                    key={item}
                    onClick={() => setFilter(item)}
                    className={`flex-1 px-4 py-2 text-sm font-medium transition-colors ${
                      filter === item
                        ? 'bg-primary text-primary-foreground'
                        : 'text-muted-foreground hover:bg-muted'
                    }`}
                  >
                    {item.charAt(0).toUpperCase() + item.slice(1)}
                    {item === 'unread' && unreadCount > 0 && (
                      <span className="ml-2 rounded bg-white/20 px-1.5 py-0.5 text-xs">
                        {unreadCount}
                      </span>
                    )}
                  </button>
                ))}
              </div>
            </div>

            <select
              value={selectedType}
              onChange={(event) => setSelectedType(event.target.value)}
              className="rounded-lg border border-border bg-card px-4 py-2 text-sm transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary/60 focus-visible:ring-2 focus-visible:ring-primary/50"
            >
              <option value="all">All Types</option>
              <option value="contradiction">Contradictions</option>
              <option value="topic_shift">Topic Shifts</option>
              <option value="document_processed">Documents</option>
              <option value="collaboration">Collaboration</option>
              <option value="email_digest">Digests</option>
              <option value="reminder">Reminders</option>
            </select>
          </div>

          {filteredNotifications.length > 0 ? (
            <div className="space-y-3" aria-live="polite">
              {filteredNotifications.map((notification) => (
                <div
                  key={notification.id}
                  className={`relative overflow-hidden rounded-xl border border-border transition-[border-color,box-shadow] hover:shadow-md ${
                    !notification.read ? 'border-l-4 border-l-primary' : ''
                  } ${getNotificationBg(notification.type, notification.severity)}`}
                >
                  <div className="p-5">
                    <div className="flex items-start gap-4">
                      <div className="mt-1 flex-shrink-0">
                        {getNotificationIcon(notification.type, notification.severity)}
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="mb-1 flex items-center justify-between gap-2">
                          <h3 className="font-semibold text-foreground">{notification.title}</h3>
                          <span className="flex-shrink-0 text-xs text-muted-foreground">
                            {formatRelativeTime(notification.created_at)}
                          </span>
                        </div>
                        <p className="mb-3 text-sm text-muted-foreground">
                          {notification.message}
                        </p>
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            {notification.vault_name && (
                              <>
                                <span className="rounded bg-muted px-2 py-1">
                                  {notification.vault_name}
                                </span>
                                <span>&bull;</span>
                              </>
                            )}
                            <span className="capitalize">
                              {notification.type.replace('_', ' ')}
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            {notification.action_url && (
                              <Link
                                href={notification.action_url}
                                onClick={() => markAsRead(notification.id)}
                                className="flex items-center gap-1 text-sm text-primary hover:underline"
                              >
                                View
                                <ChevronRight className="h-4 w-4" />
                              </Link>
                            )}
                            {!notification.read && (
                              <button
                                onClick={() => markAsRead(notification.id)}
                                aria-label={`Mark notification "${notification.title}" as read`}
                                className="rounded p-2.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                                title="Mark as read"
                              >
                                <Check className="h-4 w-4" />
                              </button>
                            )}
                            <button
                              onClick={() => deleteNotification(notification.id)}
                              aria-label={`Delete notification "${notification.title}"`}
                              className="rounded p-2.5 text-muted-foreground transition-colors hover:bg-muted hover:text-red-500 focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                              title="Delete"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-xl border border-border bg-card py-16 text-center">
              <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full bg-muted">
                {loadError ? (
                  <AlertCircle className="h-10 w-10 text-muted-foreground" />
                ) : (
                  <Bell className="h-10 w-10 text-muted-foreground" />
                )}
              </div>
              <h3 className="mb-2 text-xl font-semibold text-foreground">
                {loadError ? 'Notifications Unavailable' : 'No Notifications'}
              </h3>
              <p className="mx-auto max-w-md text-muted-foreground">
                {loadError
                  ? 'Refresh the page after the backend is available.'
                  : filter === 'unread'
                    ? "You've read all your notifications."
                    : "You're all caught up. New notifications will appear here."}
              </p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
