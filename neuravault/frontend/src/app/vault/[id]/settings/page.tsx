'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useParams } from 'next/navigation';
import { Users, Shield, Trash2, Loader2, Settings, Save } from 'lucide-react';
import { useAppStore } from '@/lib/store';
import { getVaultMembers, inviteToVault, updateMemberRole, removeMember } from '@/lib/api';
import PageWrapper from '@/components/PageWrapper';
import { logger } from '@/lib/logger';

export default function VaultSettingsPage() {
  const params = useParams();
  const vaultId = params.id as string;
  const currentVault = useAppStore((state) => state.currentVault);

  const [members, setMembers] = useState<any[]>([]);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('viewer');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  const loadMembers = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getVaultMembers(vaultId);
      setMembers(data.members || []);
    } catch (err) {
      logger.error('Failed to load members', err, { vaultId });
    } finally {
      setLoading(false);
    }
  }, [vaultId]);

  useEffect(() => {
    void loadMembers();
  }, [loadMembers]);

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    if (!inviteEmail) return;

    try {
      setSaving(true);
      await inviteToVault(vaultId, inviteEmail, inviteRole);
      setMessage(`Invitation sent to ${inviteEmail}`);
      setInviteEmail('');
      await loadMembers();
    } catch (err) {
      setMessage('Failed to send invitation');
    } finally {
      setSaving(false);
    }
  }

  async function handleRemove(memberId: string) {
    if (!confirm('Are you sure you want to remove this member?')) return;
    try {
      await removeMember(vaultId, memberId);
      await loadMembers();
    } catch (err) {
      logger.error('Failed to remove member', err, { vaultId, memberId });
    }
  }

  async function handleRoleChange(memberId: string, role: string) {
    try {
      await updateMemberRole(vaultId, memberId, role);
      await loadMembers();
    } catch (err) {
      logger.error('Failed to update role', err, { vaultId, memberId, newRole });
    }
  }

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Vault Settings"
      subtitle="Manage vault settings, members, and integrations"
    >
      <div className="max-w-3xl mx-auto space-y-8">
        {/* General Settings Card */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            <Settings className="w-5 h-5 text-primary" />
            <h2 className="text-lg font-semibold text-foreground">General</h2>
          </div>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-foreground mb-1.5">Vault Name</label>
              <input
                type="text"
                defaultValue={currentVault?.name || ''}
                className="input"
                placeholder="Enter vault name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-foreground mb-1.5">Description</label>
              <textarea
                rows={3}
                defaultValue={currentVault?.description || ''}
                className="input resize-none"
                placeholder="Describe what this vault is for"
              />
            </div>
            <div className="flex justify-end">
              <button className="btn-primary flex items-center gap-2">
                <Save className="w-4 h-4" />
                Save Changes
              </button>
            </div>
          </div>
        </div>

        {/* Team Members Card */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            <Users className="w-5 h-5 text-primary" />
            <h2 className="text-lg font-semibold text-foreground">Team Members</h2>
          </div>

          {loading ? (
            <div className="text-center py-8">
              <Loader2 className="w-6 h-6 animate-spin mx-auto text-muted-foreground" />
            </div>
          ) : (
            <div className="space-y-3 mb-6">
              {members.map((member) => (
                <div key={member.user_id} className="flex items-center justify-between p-3 bg-muted rounded-lg">
                  <div>
                    <p className="font-medium text-foreground">{member.name || member.email}</p>
                    <p className="text-sm text-muted-foreground">{member.email}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={member.role}
                      onChange={(e) => handleRoleChange(member.user_id, e.target.value)}
                      className="text-sm bg-background border border-border rounded-lg px-2 py-1"
                    >
                      <option value="viewer">Viewer</option>
                      <option value="editor">Editor</option>
                      <option value="owner">Owner</option>
                    </select>
                    <button
                      onClick={() => handleRemove(member.user_id)}
                      className="p-2 text-destructive hover:bg-destructive/10 rounded-lg transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          <form onSubmit={handleInvite} className="flex items-end gap-3">
            <div className="flex-1">
              <label className="block text-sm font-medium text-foreground mb-1.5">Invite by email</label>
              <input
                type="email"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="colleague@example.com"
                className="input"
              />
            </div>
            <select
              value={inviteRole}
              onChange={(e) => setInviteRole(e.target.value)}
              className="input w-auto bg-background"
            >
              <option value="viewer">Viewer</option>
              <option value="editor">Editor</option>
            </select>
            <button type="submit" disabled={saving || !inviteEmail} className="btn-primary">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Invite'}
            </button>
          </form>

          {message && (
            <p className="mt-3 text-sm text-center text-primary">{message}</p>
          )}
        </div>

        {/* Danger Zone Card */}
        <div className="card p-6 border-destructive/30">
          <div className="flex items-center gap-2 mb-4">
            <Shield className="w-5 h-5 text-destructive" />
            <h2 className="text-lg font-semibold text-destructive">Danger Zone</h2>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-foreground">Delete this vault</p>
              <p className="text-sm text-muted-foreground">Permanently delete the vault and all its documents. This cannot be undone.</p>
            </div>
            <button className="btn-danger flex items-center gap-2">
              <Trash2 className="w-4 h-4" />
              Delete Vault
            </button>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}
