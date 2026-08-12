'use client';

import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import PageWrapper from '@/components/PageWrapper';
import { User, CreditCard, Bell, Key, Mail, Loader2, Download, Trash2, Shield, Moon, Sun, Monitor } from 'lucide-react';
import {
  getCurrentProfile,
  updateProfile,
  gmailGetStatus,
  gmailGetAuthUrl,
  gmailDisconnect,
  exportUserData,
  deleteAccount,
  logoutAllDevices,
  setCurrentUser,
  createSubscriptionCheckout,
  createBillingPortalSession,
} from '@/lib/api';
import { useTheme } from '@/lib/theme';
import { logger } from '@/lib/logger';

export default function UserSettingsPage() {
  const searchParams = useSearchParams();
  const { setTheme, resolvedTheme } = useTheme();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [saving, setSaving] = useState(false);
  const [gmailStatus, setGmailStatus] = useState<{ connected: boolean; email: string | null } | null>(null);
  const [exporting, setExporting] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [billingLoading, setBillingLoading] = useState(false);
  const [plan, setPlan] = useState('free');
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const checkoutStatus = searchParams.get('checkout');
    if (checkoutStatus === 'success') {
      setMessage('Checkout completed. Your subscription status may take a moment to refresh.');
      setError(null);
    } else if (checkoutStatus === 'cancel') {
      setMessage('Checkout was canceled.');
      setError(null);
    }
  }, [searchParams]);

  useEffect(() => {
    async function loadSettings() {
      try {
        setLoading(true);
        const [profile] = await Promise.all([getCurrentProfile(), loadGmailStatus()]);
        setName(profile.name || '');
        setEmail(profile.email);
        setPlan(profile.plan || 'free');
      } catch (err) {
        logger.error('Failed to load settings', err);
        setError('Failed to load account settings.');
      } finally {
        setLoading(false);
      }
    }

    void loadSettings();
  }, []);

  async function loadGmailStatus() {
    try {
      const status = await gmailGetStatus();
      setGmailStatus(status);
    } catch (err) {
      logger.error('Failed to load Gmail status', err);
    }
  }

  async function handleConnectGmail() {
    try {
      const { authorization_url } = await gmailGetAuthUrl();
      window.open(authorization_url, '_blank', 'noopener,noreferrer,width=600,height=700');
    } catch (err) {
      logger.error('Failed to get Gmail auth URL', err);
    }
  }

  async function handleDisconnectGmail() {
    if (!confirm('Disconnect Gmail? You can reconnect anytime.')) return;
    try {
      await gmailDisconnect();
      setGmailStatus({ connected: false, email: null });
    } catch (err) {
      logger.error('Failed to disconnect Gmail', err);
    }
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    try {
      setSaving(true);
      setError(null);
      setMessage(null);
      const updatedUser = await updateProfile({ name });
      setName(updatedUser.name || '');
      setCurrentUser(updatedUser);
      setMessage('Settings saved.');
    } catch (err) {
      logger.error('Failed to save settings', err);
      setError(err instanceof Error ? err.message : 'Failed to save settings.');
    } finally {
      setSaving(false);
    }
  }

  async function handleExportData(format: 'json' | 'csv') {
    try {
      setExporting(true);
      const { blob, filename } = await exportUserData(format);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      logger.error('Export failed', err);
      alert('Failed to export data. Please try again.');
    } finally {
      setExporting(false);
    }
  }

  async function handleDeleteAccount() {
    if (deleteConfirm !== 'DELETE') {
      alert('Please type "DELETE" to confirm account deletion');
      return;
    }
    if (!confirm('This action is PERMANENT and IRREVERSIBLE. All your data will be lost. Continue?')) {
      return;
    }
    try {
      setDeleting(true);
      await deleteAccount(email);
      window.location.href = '/';
    } catch (err: any) {
      alert(err.message || 'Failed to delete account');
    } finally {
      setDeleting(false);
    }
  }

  async function handleSignOutAllDevices() {
    if (!confirm('Sign out all active sessions for this account?')) return;

    try {
      await logoutAllDevices();
      window.location.href = '/login';
    } catch (err) {
      logger.error('Failed to sign out all devices', err);
      setError(err instanceof Error ? err.message : 'Failed to sign out all devices.');
    }
  }

  function handleChangePassword() {
    window.location.href = '/forgot-password';
  }

  async function handleSubscriptionAction() {
    try {
      setBillingLoading(true);
      setError(null);
      setMessage(null);

      if ((plan || 'free').toLowerCase() === 'free') {
        const { checkout_url } = await createSubscriptionCheckout('pro', '/settings');
        window.location.href = checkout_url;
        return;
      }

      const { portal_url } = await createBillingPortalSession('/settings');
      window.location.href = portal_url;
    } catch (err) {
      logger.error('Failed to open billing flow', err);
      setError(err instanceof Error ? err.message : 'Failed to open billing settings.');
    } finally {
      setBillingLoading(false);
    }
  }

  if (loading) {
    return (
      <PageWrapper
        title="Account Settings"
        subtitle="Manage your preferences, integrations, and account"
        showBackButton
        backHref="/dashboard"
      >
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <Loader2 className="mx-auto mb-4 h-8 w-8 animate-spin text-primary" />
            <p className="text-muted-foreground">Loading settings…</p>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Account Settings"
      subtitle="Manage your preferences, integrations, and account"
      showBackButton
      backHref="/dashboard"
    >
      <div className="max-w-2xl space-y-6">
        {message && (
          <div aria-live="polite" className="rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700">
            {message}
          </div>
        )}
        {error && (
          <div aria-live="polite" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}
        {/* Theme Settings */}

        {/* Theme Settings */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <Sun className="w-5 h-5" />
            Appearance
          </h2>
          <p className="text-sm text-muted-foreground mb-4">
            Choose your preferred theme for the Neuravault interface.
          </p>
          <div className="flex gap-3">
            <button
              onClick={() => setTheme('light')}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border transition-colors ${
                resolvedTheme === 'light'
                  ? 'bg-primary/10 border-primary text-primary'
                  : 'bg-card border-border text-foreground hover:bg-muted'
              }`}
            >
              <Sun className="w-4 h-4" />
              <span className="text-sm font-medium">Light</span>
            </button>
            <button
              onClick={() => setTheme('dark')}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border transition-colors ${
                resolvedTheme === 'dark'
                  ? 'bg-primary/10 border-primary text-primary'
                  : 'bg-card border-border text-foreground hover:bg-muted'
              }`}
            >
              <Moon className="w-4 h-4" />
              <span className="text-sm font-medium">Dark</span>
            </button>
            <button
              onClick={() => setTheme('system')}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border transition-colors ${
                resolvedTheme === (typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
                  ? 'bg-primary/10 border-primary text-primary'
                  : 'bg-card border-border text-foreground hover:bg-muted'
              }`}
            >
              <Monitor className="w-4 h-4" />
              <span className="text-sm font-medium">System</span>
            </button>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <User className="w-5 h-5" />
            Profile
          </h2>
          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name"
                className="input"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Email</label>
              <input
                type="email"
                value={email}
                readOnly
                className="input cursor-not-allowed opacity-80"
              />
              <p className="mt-1 text-xs text-muted-foreground">Email changes are not supported from settings yet.</p>
            </div>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Save Changes'}
            </button>
          </form>
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <Mail className="w-5 h-5" />
            Gmail Integration
          </h2>
          <p className="text-sm text-muted-foreground mb-4">
            Connect your Gmail account to automatically ingest emails into your vault.
          </p>
          {gmailStatus?.connected ? (
            <div className="flex items-center justify-between p-3 bg-success/10 rounded-lg border border-success/20">
              <div>
                <p className="font-medium text-success">Connected</p>
                <p className="text-sm text-success/80">{gmailStatus.email}</p>
              </div>
              <button onClick={handleDisconnectGmail} className="text-sm text-destructive hover:underline">
                Disconnect
              </button>
            </div>
          ) : (
            <button onClick={handleConnectGmail} className="btn-primary">
              <Mail className="w-4 h-4 mr-2" />
              Connect Gmail
            </button>
          )}
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <CreditCard className="w-5 h-5" />
            Subscription
          </h2>
          <div className="flex items-center justify-between p-4 bg-primary/5 rounded-lg border border-primary/10">
            <div>
               <p className="font-medium text-foreground">{plan.charAt(0).toUpperCase() + plan.slice(1)} Plan</p>
               <p className="text-sm text-muted-foreground">
                 {plan === 'free'
                  ? 'Core AI features with limited vault and document capacity'
                  : plan === 'pro'
                    ? 'Expanded vault limits, advanced AI features, and priority support'
                    : 'Team collaboration and expanded workspace limits'}
               </p>
             </div>
            <button
              onClick={handleSubscriptionAction}
              disabled={billingLoading}
              className="inline-flex items-center gap-2 rounded-lg border border-primary/20 px-4 py-2 text-sm font-medium text-primary transition-colors hover:bg-primary/5 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {billingLoading && <Loader2 className="h-4 w-4 animate-spin" />}
              {plan === 'free' ? 'Upgrade to Pro' : 'Manage Plan'}
            </button>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <Bell className="w-5 h-5" />
            Notifications
          </h2>
          <div className="space-y-3">
            {[
              { label: 'Email digest', desc: 'Weekly summary of your knowledge activity' },
              { label: 'Contradiction alerts', desc: 'When new content contradicts existing notes' },
              { label: 'Reminder emails', desc: 'Forgotten notes you haven\'t revisited' },
            ].map((item) => (
              <label key={item.label} className="flex items-center justify-between p-3 hover:bg-muted rounded-lg cursor-pointer transition-colors">
                <div>
                  <p className="font-medium text-foreground">{item.label}</p>
                  <p className="text-sm text-muted-foreground">{item.desc}</p>
                </div>
                <input type="checkbox" defaultChecked className="w-4 h-4 text-primary rounded border-border focus:ring-primary" />
              </label>
            ))}
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <Key className="w-5 h-5" />
            Security
          </h2>
          <div className="space-y-3">
            <button onClick={handleChangePassword} className="btn-secondary w-full justify-start">
              <Key className="w-4 h-4 mr-2" />
              Change Password
            </button>
            <button onClick={handleSignOutAllDevices} className="btn-secondary w-full justify-start text-destructive hover:bg-destructive/10">
              Sign Out All Devices
            </button>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
            <Download className="w-5 h-5" />
            GDPR Data Export
          </h2>
          <p className="text-sm text-muted-foreground mb-4">
            Download all your data in JSON or CSV format. This includes your profile, documents, vaults, tags, chat history, and annotations.
          </p>
          <div className="flex gap-3">
            <button
              onClick={() => handleExportData('json')}
              disabled={exporting}
              className="btn-secondary"
            >
              {exporting ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Download className="w-4 h-4 mr-2" />}
              {exporting ? 'Exporting…' : 'Export JSON'}
            </button>
            <button
              onClick={() => handleExportData('csv')}
              disabled={exporting}
              className="btn-secondary"
            >
              {exporting ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Download className="w-4 h-4 mr-2" />}
              {exporting ? 'Exporting…' : 'Export CSV'}
            </button>
          </div>
        </div>

        <div className="card p-6 border-destructive/20 bg-destructive/5">
          <h2 className="text-lg font-semibold text-destructive mb-4 flex items-center gap-2">
            <Shield className="w-5 h-5" />
            Danger Zone
          </h2>
          <p className="text-sm text-muted-foreground mb-4">
            Once you delete your account, there is no going back. Please be certain.
          </p>
          <div className="space-y-3">
            <input
              type="text"
              value={deleteConfirm}
              onChange={(e) => setDeleteConfirm(e.target.value)}
              placeholder="Type DELETE to confirm"
              className="input border-destructive/30 focus:border-destructive focus:ring-destructive/20"
            />
            <button
              onClick={handleDeleteAccount}
              disabled={deleting || deleteConfirm !== 'DELETE'}
              className="btn-danger w-full"
            >
              {deleting ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Trash2 className="w-4 h-4 mr-2" />}
              {deleting ? 'Deleting…' : 'Delete My Account'}
            </button>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}
