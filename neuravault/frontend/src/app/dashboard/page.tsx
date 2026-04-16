'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAppStore } from '@/lib/store';
import {
  listDocuments, uploadDocument, createVault, getAccessibleVaults,
  getNotifications, getKnowledgeGraph, getTeamActivity, gmailGetStatus
} from '@/lib/api';
import { ThemeToggle } from '@/components/ThemeToggle';
import {
  Brain, Upload, FileText, MessageSquare, Network, Plus, Search, LogOut,
  ChevronDown, Folder, Bell, Menu, X, Sparkles, Settings, User, Trash2,
  MoreVertical, ChevronRight, ExternalLink, Clock, Tag, AlertTriangle,
  TrendingUp, Users, Globe, Mail, Zap, Activity, BarChart3, ArrowRight,
  Loader2, SearchSlash, BookOpen, Layers, Inbox, CheckCircle2, XCircle,
  Clock3, Link2, RefreshCw
} from 'lucide-react';

interface VaultWithStats {
  id: string;
  name: string;
  description?: string;
  is_shared: boolean;
  role?: string;
  document_count: number;
  member_count: number;
  created_at?: string;
  last_activity?: string;
  topic_count?: number;
}

interface ActivityItem {
  id: string;
  type: 'document_uploaded' | 'document_processed' | 'member_joined' | 'tag_created' | 'note_created' | 'webclip_added' | 'email_ingested';
  title: string;
  description: string;
  vault_name: string;
  vault_id: string;
  timestamp: string;
  user?: string;
}

interface DashboardStats {
  totalVaults: number;
  totalDocuments: number;
  storageUsed: string;
  activeMembers: number;
  pendingTasks: number;
  contradictions: number;
}

export default function DashboardPage() {
  const router = useRouter();
  const [vaults, setVaults] = useState<VaultWithStats[]>([]);
  const [activities, setActivities] = useState<ActivityItem[]>([]);
  const [stats, setStats] = useState<DashboardStats>({
    totalVaults: 0, totalDocuments: 0, storageUsed: '0 MB',
    activeMembers: 0, pendingTasks: 0, contradictions: 0
  });
  const [notifications, setNotifications] = useState({ unread: 0, items: [] as any[] });
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateVaultModal, setShowCreateVaultModal] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [newVaultName, setNewVaultName] = useState('');
  const [newVaultDescription, setNewVaultDescription] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [gmailConnected, setGmailConnected] = useState(false);
  const [recentSearches, setRecentSearches] = useState<string[]>([]);

  const setUserId = useAppStore((state) => state.setUserId);
  const setCurrentVault = useAppStore((state) => state.setCurrentVault);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userStr = localStorage.getItem('user');

    if (!token || !userStr) {
      router.push('/login');
      return;
    }

    const user = JSON.parse(userStr);
    setUserId(user.id);

    async function loadDashboardData() {
      try {
        setIsLoading(true);

        const accessibleVaults = await getAccessibleVaults();

        const vaultsWithStats = await Promise.all(
          accessibleVaults.map(async (vaultAccess: any) => {
            try {
              const [docs, graph, teamActivity] = await Promise.all([
                listDocuments(vaultAccess.vault_id).catch(() => []),
                getKnowledgeGraph(vaultAccess.vault_id).catch(() => ({ nodes: [], links: [] })),
                getTeamActivity(vaultAccess.vault_id, 7).catch(() => null)
              ]);

              return {
                id: vaultAccess.vault_id,
                name: vaultAccess.vault_name,
                is_shared: !vaultAccess.is_owner,
                role: vaultAccess.role,
                document_count: docs.length || 0,
                member_count: graph.nodes?.length || 1,
                topic_count: teamActivity?.topics?.length || 0,
                last_activity: teamActivity?.periods?.[0]?.end_date || new Date().toISOString()
              };
            } catch (e) {
              return {
                id: vaultAccess.vault_id,
                name: vaultAccess.vault_name,
                is_shared: !vaultAccess.is_owner,
                role: vaultAccess.role,
                document_count: 0,
                member_count: 1,
                topic_count: 0,
                last_activity: new Date().toISOString()
              };
            }
          })
        );

        setVaults(vaultsWithStats);

        const totalDocs = vaultsWithStats.reduce((sum, v) => sum + v.document_count, 0);
        const totalMembers = new Set(vaultsWithStats.map(v => v.id)).size;

        setStats({
          totalVaults: vaultsWithStats.length,
          totalDocuments: totalDocs,
          storageUsed: `${(totalDocs * 2.5).toFixed(1)} MB`,
          activeMembers: totalMembers,
          pendingTasks: vaultsWithStats.filter(v => v.role === 'owner').length,
          contradictions: 0
        });

        if (vaultsWithStats.length > 0) {
          try {
            const notifs = await getNotifications(vaultsWithStats[0].id, 5);
            setNotifications({
              unread: notifs.notifications?.filter((n: any) => !n.read).length || 0,
              items: notifs.notifications || []
            });
          } catch (e) {
            // Notifications might not be available
          }
        }

        try {
          const gmailStatus = await gmailGetStatus();
          setGmailConnected(gmailStatus.connected);
        } catch (e) {
          setGmailConnected(false);
        }

        const savedSearches = localStorage.getItem('recent_searches');
        if (savedSearches) {
          setRecentSearches(JSON.parse(savedSearches).slice(0, 5));
        }

      } catch (error) {
        console.error('Failed to load dashboard:', error);
      } finally {
        setIsLoading(false);
      }
    }

    loadDashboardData();
  }, [router, setUserId]);

  const handleCreateVault = async () => {
    if (!newVaultName.trim()) return;

    setIsCreating(true);
    try {
      const vault = await createVault(newVaultName, newVaultDescription || undefined);
      const newVaultWithStats: VaultWithStats = {
        ...vault,
        document_count: 0,
        member_count: 1,
        topic_count: 0,
        last_activity: new Date().toISOString(),
        is_shared: false,
        role: 'owner'
      };
      setVaults([newVaultWithStats, ...vaults]);
      setStats(prev => ({ ...prev, totalVaults: prev.totalVaults + 1 }));
      setShowCreateVaultModal(false);
      setNewVaultName('');
      setNewVaultDescription('');
    } catch (error) {
      console.error('Failed to create vault:', error);
      alert('Failed to create vault. Please try again.');
    } finally {
      setIsCreating(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files) return;
    const file = e.target.files[0];
    if (!file || vaults.length === 0) return;
    try {
      await uploadDocument(file, vaults[0].id);
      const docs = await listDocuments(vaults[0].id);
      setVaults(prev =>
        prev.map(v => v.id === vaults[0].id ? { ...v, document_count: docs.length } : v)
      );
    } catch (error) {
      console.error('Upload failed:', error);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUserId(null);
    setCurrentVault(null);
    router.push('/login');
  };

  const openVaultComposer = (mode: 'note' | 'url') => {
    const primaryVaultId = vaults[0]?.id;
    if (!primaryVaultId) {
      setShowCreateVaultModal(true);
      return;
    }

    router.push(`/vault/${primaryVaultId}?compose=${mode}`);
  };

  const openVaultRoute = (path: 'contradictions' | 'timeline') => {
    const primaryVaultId = vaults[0]?.id;
    if (!primaryVaultId) {
      setShowCreateVaultModal(true);
      return;
    }

    router.push(`/vault/${primaryVaultId}/${path}`);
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
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center mx-auto mb-4 animate-pulse">
            <Brain className="w-7 h-7 text-white" />
          </div>
          <p className="text-muted-foreground font-medium">Loading your dashboardâ€¦</p>
        </div>
      </div>
    );
  }

  const user = typeof window !== 'undefined' ? JSON.parse(localStorage.getItem('user') || '{}') : {};

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="bg-card border-b border-border sticky top-0 z-30">
        <div className="px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <Link href="/dashboard" className="flex items-center gap-2 group">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center shadow-sm group-hover:shadow-md transition-[background-color,border-color,box-shadow,transform,opacity,color]">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <span className="font-bold text-xl text-foreground hidden sm:block">Neuravault</span>
            </Link>

            <div className="flex items-center gap-2">
              <div className="relative">
                <button
                  onClick={() => setShowNotifications(!showNotifications)}
                  aria-label="Open notifications"
                  className="p-2.5 text-muted-foreground hover:bg-muted rounded-xl relative transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  <Bell className="w-5 h-5" />
                  {notifications.unread > 0 && (
                    <span className="absolute top-1.5 right-1.5 w-2.5 h-2.5 bg-destructive rounded-full ring-2 ring-card" />
                  )}
                </button>

                {showNotifications && (
                  <div className="absolute right-0 mt-2 w-80 bg-card rounded-xl border border-border shadow-lg py-2 animate-fade-in z-50">
                    <div className="px-4 py-2 border-b border-border flex items-center justify-between">
                      <p className="font-medium text-foreground text-sm">Notifications</p>
                      {notifications.unread > 0 && (
                        <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded-full">
                          {notifications.unread} new
                        </span>
                      )}
                    </div>
                    {notifications.items.length === 0 ? (
                      <div className="px-4 py-6 text-center text-muted-foreground text-sm">
                        <Bell className="w-8 h-8 mx-auto mb-2 opacity-40" />
                        No notifications yet
                      </div>
                    ) : (
                      notifications.items.slice(0, 5).map((notif: any, idx: number) => (
                        <div key={idx} className={`px-4 py-3 hover:bg-muted transition-colors ${!notif.read ? 'bg-primary/5' : ''}`}>
                          <p className="text-sm text-foreground font-medium">{notif.title}</p>
                          <p className="text-xs text-muted-foreground mt-0.5">{notif.message}</p>
                        </div>
                      ))
                    )}
                    <div className="border-t border-border mt-2 pt-2 px-4">
                      <Link href="/notifications" className="text-sm text-primary hover:underline flex items-center gap-1 py-1">
                        View all notifications
                        <ChevronRight className="w-4 h-4" />
                      </Link>
                    </div>
                  </div>
                )}
              </div>

              <ThemeToggle variant="icon" />

              <div className="h-6 w-px bg-border mx-1" />

              <div className="relative">
                <button
                  onClick={() => setShowUserMenu(!showUserMenu)}
                  aria-label="Open user menu"
                  className="flex items-center gap-2 p-2.5 text-muted-foreground hover:bg-muted rounded-xl transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white text-sm font-medium">
                    {user.name?.charAt(0).toUpperCase() || 'U'}
                  </div>
                  <ChevronDown className="w-4 h-4" />
                </button>

                {showUserMenu && (
                  <div className="absolute right-0 mt-2 w-56 bg-card rounded-xl border border-border shadow-lg py-2 animate-fade-in z-50">
                    <div className="px-4 py-2 border-b border-border">
                      <p className="font-medium text-foreground text-sm">{user.name || 'User'}</p>
                      <p className="text-xs text-muted-foreground truncate">{user.email || ''}</p>
                    </div>
                    <Link href="/profile" onClick={() => setShowUserMenu(false)} className="flex items-center gap-3 px-4 py-2.5 text-foreground hover:bg-muted transition-colors text-sm">
                      <User className="w-4 h-4" />
                      Profile
                    </Link>
                    <Link href="/settings" onClick={() => setShowUserMenu(false)} className="flex items-center gap-3 px-4 py-2.5 text-foreground hover:bg-muted transition-colors text-sm">
                      <Settings className="w-4 h-4" />
                      Settings
                    </Link>
                    <div className="border-t border-border my-2" />
                    <button onClick={handleLogout} className="w-full flex items-center gap-3 px-4 py-2.5 text-destructive hover:bg-destructive/10 transition-colors text-sm text-left">
                      <LogOut className="w-4 h-4" />
                      Sign Out
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="p-4 sm:p-6 lg:p-8">
        <div className="max-w-7xl mx-auto space-y-8">

          {/* Welcome + Quick Stats */}
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-foreground">
                Welcome back, {user.name?.split(' ')[0] || 'User'}!
              </h1>
              <p className="text-muted-foreground mt-1">
                Here&apos;s what&apos;s happening across your knowledge vaults
              </p>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={() => setShowCreateVaultModal(true)}
                className="px-4 py-2.5 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 flex items-center gap-2 text-sm font-medium shadow-sm hover:shadow-md transition-[background-color,border-color,box-shadow,transform,opacity,color]"
              >
                <Plus className="w-4 h-4" />
                New Vault
              </button>
            </div>
          </div>

          {/* Stats Overview */}
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
            {[
              { label: 'Vaults', value: stats.totalVaults, icon: Folder, color: 'text-blue-500', bg: 'bg-blue-50' },
              { label: 'Documents', value: stats.totalDocuments, icon: FileText, color: 'text-green-500', bg: 'bg-green-50' },
              { label: 'Storage', value: stats.storageUsed, icon: Layers, color: 'text-purple-500', bg: 'bg-purple-50' },
              { label: 'Members', value: stats.activeMembers, icon: Users, color: 'text-orange-500', bg: 'bg-orange-50' },
              { label: 'Tasks', value: stats.pendingTasks, icon: CheckCircle2, color: 'text-yellow-500', bg: 'bg-yellow-50' },
              { label: 'Alerts', value: stats.contradictions, icon: AlertTriangle, color: 'text-red-500', bg: 'bg-red-50' },
            ].map((stat, idx) => (
              <div key={idx} className="bg-card p-4 rounded-xl border border-border hover:shadow-md transition-shadow">
                <div className={`w-10 h-10 rounded-lg ${stat.bg} flex items-center justify-center mb-3`}>
                  <stat.icon className={`w-5 h-5 ${stat.color}`} />
                </div>
                <p className="text-2xl font-bold text-foreground">{stat.value}</p>
                <p className="text-sm text-muted-foreground">{stat.label}</p>
              </div>
            ))}
          </div>

          {/* Quick Actions Bar */}
          <div className="bg-gradient-to-r from-primary-500 to-primary-600 rounded-2xl p-6 text-white">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div>
                <h2 className="text-xl font-bold flex items-center gap-2">
                  <Zap className="w-5 h-5" />
                  Quick Actions
                </h2>
                <p className="text-primary-100 mt-1">Get things done quickly with these shortcuts</p>
              </div>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => setShowCreateVaultModal(true)}
                  className="px-4 py-2.5 bg-white/20 hover:bg-white/30 rounded-xl flex items-center gap-2 text-sm font-medium transition-colors backdrop-blur-sm focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  <Folder className="w-4 h-4" />
                  New Vault
                </button>
                <label className="px-4 py-2.5 bg-white/20 hover:bg-white/30 rounded-xl flex items-center gap-2 text-sm font-medium transition-colors cursor-pointer backdrop-blur-sm">
                  <Upload className="w-4 h-4" />
                  Upload
                  <input type="file" className="hidden" onChange={handleFileUpload} />
                </label>
                <button
                  onClick={() => openVaultComposer('note')}
                  className="px-4 py-2.5 bg-white/20 hover:bg-white/30 rounded-xl flex items-center gap-2 text-sm font-medium transition-colors backdrop-blur-sm focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  <FileText className="w-4 h-4" />
                  New Note
                </button>
                <button
                  onClick={() => openVaultComposer('url')}
                  className="px-4 py-2.5 bg-white/20 hover:bg-white/30 rounded-xl flex items-center gap-2 text-sm font-medium transition-colors backdrop-blur-sm focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  <Globe className="w-4 h-4" />
                  Web Clip
                </button>
              </div>
            </div>
          </div>

          {/* Main Grid */}
          <div className="grid lg:grid-cols-3 gap-8">
            {/* Left Column */}
            <div className="lg:col-span-2 space-y-8">
              {/* Vaults Section */}
              <section id="vaults">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
                    <Folder className="w-5 h-5 text-primary" />
                    Your Vaults
                  </h2>
                  <Link href="/dashboard#vaults" className="text-sm text-primary hover:underline flex items-center gap-1">
                    View all
                    <ChevronRight className="w-4 h-4" />
                  </Link>
                </div>
                <div className="grid sm:grid-cols-2 gap-4">
                  {vaults.slice(0, 4).map((vault) => (
                    <Link
                      key={vault.id}
                      href={`/vault/${vault.id}`}
                      className="group bg-card p-5 rounded-xl border border-border hover:border-primary/50 hover:shadow-lg transition-[background-color,border-color,box-shadow,transform,opacity,color]"
                    >
                      <div className="flex items-start justify-between mb-3">
                        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                          vault.is_shared ? 'bg-orange-100 text-orange-600' : 'bg-primary/10 text-primary'
                        }`}>
                          {vault.is_shared ? <Users className="w-6 h-6" /> : <Folder className="w-6 h-6" />}
                        </div>
                        {vault.role && (
                          <span className={`text-xs px-2 py-1 rounded-full font-medium ${
                            vault.role === 'owner' ? 'bg-primary/10 text-primary' :
                            vault.role === 'editor' ? 'bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400' :
                            'bg-muted text-muted-foreground'
                          }`}>
                            {vault.role}
                          </span>
                        )}
                      </div>
                      <h3 className="font-semibold text-foreground mb-1 group-hover:text-primary transition-colors">
                        {vault.name}
                      </h3>
                      {vault.description && (
                        <p className="text-sm text-muted-foreground line-clamp-1 mb-2">{vault.description}</p>
                      )}
                      <div className="flex items-center gap-3 text-xs text-muted-foreground mt-3">
                        <span className="flex items-center gap-1">
                          <FileText className="w-3.5 h-3.5" />
                          {vault.document_count}
                        </span>
                        <span className="flex items-center gap-1">
                          <Users className="w-3.5 h-3.5" />
                          {vault.member_count}
                        </span>
                        {vault.topic_count !== undefined && vault.topic_count > 0 && (
                          <span className="flex items-center gap-1">
                            <Tag className="w-3.5 h-3.5" />
                            {vault.topic_count}
                          </span>
                        )}
                      </div>
                    </Link>
                  ))}
                </div>
              </section>

              {/* Recent Activity Feed */}
              <section>
                <h2 className="text-lg font-semibold text-foreground flex items-center gap-2 mb-4">
                  <Activity className="w-5 h-5 text-primary" />
                  Recent Activity
                </h2>
                <div className="bg-card rounded-xl border border-border">
                  {activities.length === 0 ? (
                    <div className="p-8 text-center text-muted-foreground">
                      <Clock className="w-12 h-12 mx-auto mb-3 opacity-40" />
                      <p>No recent activity</p>
                      <p className="text-sm mt-1">Activity from your vaults will appear here</p>
                    </div>
                  ) : (
                    <div className="divide-y divide-border">
                      {activities.slice(0, 10).map((activity) => (
                        <div key={activity.id} className="p-4 hover:bg-muted/50 transition-colors">
                          <div className="flex items-start gap-3">
                            <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                              {activity.type === 'document_uploaded' && <Upload className="w-4 h-4 text-primary" />}
                              {activity.type === 'document_processed' && <CheckCircle2 className="w-4 h-4 text-green-500" />}
                              {activity.type === 'member_joined' && <Users className="w-4 h-4 text-blue-500" />}
                              {activity.type === 'tag_created' && <Tag className="w-4 h-4 text-orange-500" />}
                              {activity.type === 'note_created' && <FileText className="w-4 h-4 text-purple-500" />}
                              {activity.type === 'webclip_added' && <Globe className="w-4 h-4 text-cyan-500" />}
                              {activity.type === 'email_ingested' && <Mail className="w-4 h-4 text-red-500" />}
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium text-foreground">{activity.title}</p>
                              <p className="text-xs text-muted-foreground mt-0.5">{activity.description}</p>
                              <div className="flex items-center gap-2 mt-2 text-xs text-muted-foreground">
                                <Link href={`/vault/${activity.vault_id}`} className="text-primary hover:underline">
                                  {activity.vault_name}
                                </Link>
                                <span>|</span>
                                <span>{formatRelativeTime(activity.timestamp)}</span>
                              </div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </section>
            </div>

            {/* Right Column */}
            <div className="space-y-8">
              {/* Quick Actions Card */}
              <section className="bg-card rounded-xl border border-border p-5">
                <h3 className="font-semibold text-foreground mb-4 flex items-center gap-2">
                  <Zap className="w-4 h-4 text-primary" />
                  Quick Actions
                </h3>
                <div className="space-y-2">
                  <button
                    onClick={() => setShowCreateVaultModal(true)}
                    className="w-full flex items-center gap-3 px-4 py-3 bg-muted hover:bg-accent rounded-lg transition-colors text-left focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                  >
                    <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
                      <Folder className="w-4 h-4 text-primary" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">Create Vault</p>
                      <p className="text-xs text-muted-foreground">Start a new knowledge space</p>
                    </div>
                  </button>

                  <label className="w-full flex items-center gap-3 px-4 py-3 bg-muted hover:bg-accent rounded-lg transition-colors text-left cursor-pointer">
                    <div className="w-8 h-8 rounded-lg bg-green-100 flex items-center justify-center">
                      <Upload className="w-4 h-4 text-green-600" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">Upload Document</p>
                      <p className="text-xs text-muted-foreground">Add PDFs, docs, or text files</p>
                    </div>
                    <input type="file" className="hidden" onChange={handleFileUpload} />
                  </label>

                  <button
                    onClick={() => openVaultComposer('note')}
                    className="w-full flex items-center gap-3 px-4 py-3 bg-muted hover:bg-accent rounded-lg transition-colors text-left focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                  >
                    <div className="w-8 h-8 rounded-lg bg-purple-100 flex items-center justify-center">
                      <FileText className="w-4 h-4 text-purple-600" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">New Note</p>
                      <p className="text-xs text-muted-foreground">Create a quick note</p>
                    </div>
                  </button>

                  <button
                    onClick={() => openVaultComposer('url')}
                    className="w-full flex items-center gap-3 px-4 py-3 bg-muted hover:bg-accent rounded-lg transition-colors text-left focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                  >
                    <div className="w-8 h-8 rounded-lg bg-cyan-100 flex items-center justify-center">
                      <Globe className="w-4 h-4 text-cyan-600" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">Web Clip</p>
                      <p className="text-xs text-muted-foreground">Save a web page</p>
                    </div>
                  </button>

                  {gmailConnected && (
                    <button
                      onClick={() => router.push('/gmail')}
                      className="w-full flex items-center gap-3 px-4 py-3 bg-muted hover:bg-accent rounded-lg transition-colors text-left focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                    >
                      <div className="w-8 h-8 rounded-lg bg-red-100 flex items-center justify-center">
                        <Mail className="w-4 h-4 text-red-600" />
                      </div>
                      <div>
                        <p className="text-sm font-medium text-foreground">Gmail</p>
                        <p className="text-xs text-muted-foreground">Import emails</p>
                      </div>
                    </button>
                  )}
                </div>
              </section>

              {/* AI Recommendations */}
              <section className="bg-gradient-to-br from-primary-50 to-purple-50 dark:from-primary-900/20 dark:to-purple-900/20 rounded-xl border border-primary-200 dark:border-primary-800 p-5">
                <h3 className="font-semibold text-foreground mb-3 flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-primary" />
                  AI Recommendations
                </h3>
                <div className="space-y-2">
                  {stats.contradictions > 0 && (
                    <button
                      onClick={() => openVaultRoute('contradictions')}
                      className="w-full flex items-center gap-3 px-3 py-2.5 bg-white/50 dark:bg-white/10 rounded-lg hover:bg-white/80 dark:hover:bg-white/20 transition-colors text-left"
                    >
                      <AlertTriangle className="w-4 h-4 text-orange-500" />
                      <span className="text-sm text-foreground">Review {stats.contradictions} contradictions</span>
                    </button>
                  )}
                  {vaults.some(v => v.document_count > 0 && !v.topic_count) && (
                    <button
                      onClick={() => vaults[0] && router.push(`/vault/${vaults[0].id}/tags`)}
                      className="w-full flex items-center gap-3 px-3 py-2.5 bg-white/50 dark:bg-white/10 rounded-lg hover:bg-white/80 dark:hover:bg-white/20 transition-colors text-left"
                    >
                      <Tag className="w-4 h-4 text-blue-500" />
                      <span className="text-sm text-foreground">Generate tags for your vaults</span>
                    </button>
                  )}
                  <button
                    onClick={() => openVaultRoute('timeline')}
                    className="w-full flex items-center gap-3 px-3 py-2.5 bg-white/50 dark:bg-white/10 rounded-lg hover:bg-white/80 dark:hover:bg-white/20 transition-colors text-left"
                  >
                    <TrendingUp className="w-4 h-4 text-green-500" />
                    <span className="text-sm text-foreground">Explore knowledge trends</span>
                  </button>
                </div>
              </section>

              {/* Recent Searches */}
              {recentSearches.length > 0 && (
                <section className="bg-card rounded-xl border border-border p-5">
                  <h3 className="font-semibold text-foreground mb-3 flex items-center gap-2">
                    <SearchSlash className="w-4 h-4 text-primary" />
                    Recent Searches
                  </h3>
                  <div className="space-y-2">
                    {recentSearches.map((search, idx) => (
                      <button
                        key={idx}
                        onClick={() => vaults[0] && router.push(`/vault/${vaults[0].id}/search?q=${encodeURIComponent(search)}`)}
                        className="w-full flex items-center gap-3 px-3 py-2 hover:bg-muted rounded-lg transition-colors text-left"
                      >
                        <Search className="w-4 h-4 text-muted-foreground" />
                        <span className="text-sm text-foreground truncate">{search}</span>
                      </button>
                    ))}
                  </div>
                </section>
              )}
            </div>
          </div>
        </div>
      </main>

      {/* Create Vault Modal */}
      {showCreateVaultModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-card rounded-2xl border border-border shadow-xl max-w-md w-full p-6 animate-fade-in">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-foreground">Create New Vault</h2>
              <button
                onClick={() => setShowCreateVaultModal(false)}
                aria-label="Close create vault dialog"
                className="p-2.5 hover:bg-muted rounded-lg transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-foreground mb-1.5">Vault Name</label>
                <input
                  type="text"
                  value={newVaultName}
                  onChange={(e) => setNewVaultName(e.target.value)}
                  placeholder="e.g., Research Papers, Project Ideas..."
                  className="input"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-foreground mb-1.5">Description (optional)</label>
                <textarea
                  value={newVaultDescription}
                  onChange={(e) => setNewVaultDescription(e.target.value)}
                  placeholder="What will you store in this vault?"
                  rows={3}
                  className="input resize-none"
                />
              </div>
              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => setShowCreateVaultModal(false)}
                  className="flex-1 px-4 py-2.5 bg-muted text-foreground rounded-xl hover:bg-accent transition-colors font-medium"
                >
                  Cancel
                </button>
                <button
                  onClick={handleCreateVault}
                  disabled={!newVaultName.trim() || isCreating}
                  className="flex-1 px-4 py-2.5 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-[background-color,border-color,box-shadow,transform,opacity,color] font-medium flex items-center justify-center gap-2"
                >
                  {isCreating ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Creatingâ€¦
                    </>
                  ) : (
                    <>
                      <Plus className="w-4 h-4" />
                      Create Vault
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

