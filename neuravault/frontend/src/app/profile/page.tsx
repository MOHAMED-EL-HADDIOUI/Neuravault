'use client';

import React, { useState, useEffect, useCallback } from 'react';
import Image from 'next/image';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import PageWrapper from '@/components/PageWrapper';
import {
  User,
  Mail,
  Calendar,
  Shield,
  CreditCard,
  Camera,
  Save,
  Loader2,
  ChevronRight,
  FileText,
  CheckCircle,
  AlertCircle,
  X,
  Brain,
  Settings
} from 'lucide-react';
import {
  getCurrentUser,
  getCurrentProfile,
  getProfileStats,
  updateProfile,
  type UserProfile,
  type UserStats,
} from '@/lib/api';

export default function ProfilePage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [stats, setStats] = useState<UserStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Form state
  const [name, setName] = useState('');
  const [avatarUrl, setAvatarUrl] = useState('');

  const loadUserData = useCallback(async () => {
    try {
      setIsLoading(true);

      // Get current user from localStorage
      const currentUser = getCurrentUser();
      if (!currentUser) {
        router.push('/login');
        return;
      }

      const [profile, profileStats] = await Promise.all([
        getCurrentProfile(),
        getProfileStats(),
      ]);
      setUser(profile);
      setName(profile.name || '');
      setAvatarUrl(profile.avatar_url || '');
      setStats(profileStats);

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load profile');
    } finally {
      setIsLoading(false);
    }
  }, [router]);

  useEffect(() => {
    void loadUserData();
  }, [loadUserData]);

  const handleSave = async () => {
    if (!user) return;

    try {
      setIsSaving(true);
      setError(null);
      setSuccess(null);

      const updatedUser = await updateProfile({
        name,
        avatar_url: avatarUrl,
      });

      setUser({
        ...user,
        name: updatedUser.name,
        avatar_url: avatarUrl,
      });

      // Update localStorage
      localStorage.setItem('user', JSON.stringify(updatedUser));

      setSuccess('Profile updated successfully!');
      setTimeout(() => setSuccess(null), 3000);

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update profile');
    } finally {
      setIsSaving(false);
    }
  };

  const getPlanBadge = (plan: string) => {
    const planColors: Record<string, string> = {
      free: 'bg-muted text-muted-foreground',
      pro: 'bg-primary/10 text-primary',
      team: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
    };
    return (
      <span className={`px-3 py-1 rounded-full text-sm font-medium ${planColors[plan.toLowerCase()] || planColors.free}`}>
        {plan.charAt(0).toUpperCase() + plan.slice(1)}
      </span>
    );
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
          <p className="text-muted-foreground">Loading profile...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-destructive mx-auto mb-4" />
          <p className="text-muted-foreground mb-4">Please sign in to view your profile</p>
          <Link
            href="/login"
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90"
          >
            Sign In
          </Link>
        </div>
      </div>
    );
  }

  return (
    <PageWrapper
      title="My Profile"
      subtitle="Manage your account settings and preferences"
      showBackButton
      backHref="/dashboard"
      actions={
        <button
          onClick={handleSave}
          disabled={isSaving}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 disabled:opacity-50 transition-colors"
        >
          {isSaving ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Save className="w-4 h-4" />
          )}
          <span className="hidden sm:inline">Save Changes</span>
        </button>
      }
    >
      <div>
        {/* Alerts */}
        {error && (
          <div aria-live="polite" className="mb-6 bg-destructive/10 border border-destructive/20 rounded-lg p-4 flex items-center gap-3 animate-fade-in">
            <AlertCircle className="w-5 h-5 text-destructive flex-shrink-0" />
            <p className="text-destructive">{error}</p>
            <button
              onClick={() => setError(null)}
              aria-label="Dismiss profile error"
              className="ml-auto p-2.5 hover:bg-destructive/10 rounded focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
            >
              <X className="w-4 h-4 text-destructive" />
            </button>
          </div>
        )}

        {success && (
          <div aria-live="polite" className="mb-6 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4 flex items-center gap-3 animate-fade-in">
            <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400 flex-shrink-0" />
            <p className="text-green-700 dark:text-green-300">{success}</p>
            <button
              onClick={() => setSuccess(null)}
              aria-label="Dismiss profile success message"
              className="ml-auto p-2.5 hover:bg-green-100 dark:hover:bg-green-900/30 rounded focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
            >
              <X className="w-4 h-4 text-green-600 dark:text-green-400" />
            </button>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - Profile Info */}
          <div className="lg:col-span-2 space-y-6">
            {/* Profile Card */}
            <div className="bg-card rounded-xl border border-border shadow-sm overflow-hidden">
              <div className="h-32 bg-gradient-to-r from-primary to-purple-600" />
              <div className="px-6 pb-6">
                <div className="relative -mt-12 mb-4">
                  <div className="w-24 h-24 rounded-full bg-card p-1 shadow-lg">
                    <div className="relative w-full h-full rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center overflow-hidden text-white text-2xl font-bold">
                      {avatarUrl ? (
                        <Image
                          src={avatarUrl}
                          alt="Profile avatar"
                          fill
                          sizes="96px"
                          className="object-cover"
                        />
                      ) : (
                        name ? name.charAt(0).toUpperCase() : user.email.charAt(0).toUpperCase()
                      )}
                    </div>
                  </div>
                  <button aria-label="Update avatar URL" className="absolute bottom-0 right-0 p-2 bg-card rounded-full shadow-lg border border-border hover:bg-muted transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                    <Camera className="w-4 h-4 text-muted-foreground" />
                  </button>
                </div>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-foreground mb-1">Display Name</label>
                    <input
                      type="text"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Your name"
                      className="w-full px-4 py-2 border border-input rounded-lg bg-background focus:ring-2 focus:ring-primary focus:border-primary"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-foreground mb-1">Avatar URL</label>
                    <input
                      type="url"
                      value={avatarUrl}
                      onChange={(e) => setAvatarUrl(e.target.value)}
                      placeholder="https://example.com/avatar.jpg"
                      className="w-full px-4 py-2 border border-input rounded-lg bg-background focus:ring-2 focus:ring-primary focus:border-primary"
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* Account Details */}
            <div className="bg-card rounded-xl border border-border shadow-sm p-6">
              <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
                <User className="w-5 h-5 text-primary" />
                Account Details
              </h2>
              <div className="space-y-4">
                <div className="flex items-center justify-between py-3 border-b border-border">
                  <div className="flex items-center gap-3">
                    <Mail className="w-5 h-5 text-muted-foreground" />
                    <div>
                      <p className="text-sm font-medium text-foreground">Email Address</p>
                      <p className="text-sm text-muted-foreground">{user.email}</p>
                    </div>
                  </div>
                  {user.is_verified ? (
                    <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full flex items-center gap-1 dark:bg-green-900/30 dark:text-green-400">
                      <CheckCircle className="w-3 h-3" />
                      Verified
                    </span>
                  ) : (
                    <span className="px-2 py-1 bg-yellow-100 text-yellow-700 text-xs rounded-full flex items-center gap-1 dark:bg-yellow-900/30 dark:text-yellow-400">
                      <AlertCircle className="w-3 h-3" />
                      Unverified
                    </span>
                  )}
                </div>

                <div className="flex items-center justify-between py-3 border-b border-border">
                  <div className="flex items-center gap-3">
                    <Calendar className="w-5 h-5 text-muted-foreground" />
                    <div>
                      <p className="text-sm font-medium text-foreground">Member Since</p>
                  <p className="text-sm text-muted-foreground">
                    {new Date(user.created_at || Date.now()).toLocaleDateString()}
                  </p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between py-3">
                  <div className="flex items-center gap-3">
                    <Shield className="w-5 h-5 text-muted-foreground" />
                    <div>
                      <p className="text-sm font-medium text-foreground">Account Type</p>
                      <p className="text-sm text-muted-foreground">{user.plan || 'Free'} Plan</p>
                    </div>
                  </div>
                  {getPlanBadge(user.plan || 'free')}
                </div>
              </div>
            </div>
          </div>

          {/* Right Column - Stats & Activity */}
          <div className="space-y-6">
            {/* Stats Card */}
            <div className="bg-card rounded-xl border border-border shadow-sm p-6">
              <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
                <Brain className="w-5 h-5 text-primary" />
                Your Stats
              </h2>
              <div className="grid grid-cols-2 gap-4">
                <div className="text-center p-4 bg-muted rounded-lg">
                  <p className="text-2xl font-bold text-primary">{stats?.total_vaults || 0}</p>
                  <p className="text-sm text-muted-foreground">Vaults</p>
                </div>
                <div className="text-center p-4 bg-muted rounded-lg">
                  <p className="text-2xl font-bold text-primary">{stats?.total_documents || 0}</p>
                  <p className="text-sm text-muted-foreground">Documents</p>
                </div>
                <div className="text-center p-4 bg-muted rounded-lg">
                  <p className="text-2xl font-bold text-primary">{(stats?.total_words || 0).toLocaleString()}</p>
                  <p className="text-sm text-muted-foreground">Words</p>
                </div>
                <div className="text-center p-4 bg-muted rounded-lg">
                  <p className="text-2xl font-bold text-primary">{stats?.storage_used_mb || 0}</p>
                  <p className="text-sm text-muted-foreground">MB Used</p>
                </div>
              </div>
              <p className="mt-4 text-sm text-muted-foreground">
                Shared vaults: {stats?.shared_vaults || 0}
              </p>
            </div>

            {/* Quick Actions */}
            <div className="bg-card rounded-xl border border-border shadow-sm p-6">
              <h2 className="text-lg font-semibold text-foreground mb-4">Quick Actions</h2>
              <div className="space-y-2">
                <Link
                  href="/settings"
                  className="flex items-center gap-3 p-3 rounded-lg hover:bg-muted transition-colors group"
                >
                  <div className="w-10 h-10 rounded-lg bg-muted flex items-center justify-center group-hover:bg-primary/10 transition-colors">
                    <Settings className="w-5 h-5 text-muted-foreground group-hover:text-primary" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-foreground">Settings</p>
                    <p className="text-sm text-muted-foreground">Manage your preferences</p>
                  </div>
                  <ChevronRight className="w-5 h-5 text-muted-foreground" />
                </Link>

                <Link
                  href="/dashboard"
                  className="flex items-center gap-3 p-3 rounded-lg hover:bg-muted transition-colors group"
                >
                  <div className="w-10 h-10 rounded-lg bg-muted flex items-center justify-center group-hover:bg-primary/10 transition-colors">
                    <FileText className="w-5 h-5 text-muted-foreground group-hover:text-primary" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-foreground">My Documents</p>
                    <p className="text-sm text-muted-foreground">View all your documents</p>
                  </div>
                  <ChevronRight className="w-5 h-5 text-muted-foreground" />
                </Link>

                <Link
                  href="/dashboard#vaults"
                  className="flex items-center gap-3 p-3 rounded-lg hover:bg-muted transition-colors group"
                >
                  <div className="w-10 h-10 rounded-lg bg-muted flex items-center justify-center group-hover:bg-primary/10 transition-colors">
                    <Brain className="w-5 h-5 text-muted-foreground group-hover:text-primary" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-foreground">My Vaults</p>
                    <p className="text-sm text-muted-foreground">Manage your knowledge vaults</p>
                  </div>
                  <ChevronRight className="w-5 h-5 text-muted-foreground" />
                </Link>
              </div>
            </div>

            {/* Upgrade Card (for free users) */}
            {(user.plan || 'free').toLowerCase() === 'free' && (
              <div className="bg-gradient-to-br from-primary to-purple-600 rounded-xl shadow-lg p-6 text-white">
                <h3 className="font-semibold text-lg mb-2">Upgrade to Pro</h3>
                <p className="text-sm text-white/80 mb-4">
                  Unlock unlimited vaults, YouTube ingestion, and priority support.
                </p>
                <Link
                  href="/settings?tab=subscription"
                  className="inline-flex items-center gap-2 px-4 py-2 bg-white text-primary-foreground rounded-lg font-medium hover:bg-white/90 transition-colors"
                >
                  <CreditCard className="w-4 h-4" />
                  Upgrade Now
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}
