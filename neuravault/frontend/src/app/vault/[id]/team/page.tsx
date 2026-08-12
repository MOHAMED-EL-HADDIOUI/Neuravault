'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { getTeamGraph, getTeamActivity, getTeamLeaderboard, getVaultMembers, inviteToVault, updateMemberRole, removeMember, TeamMember } from '@/lib/api';
import PageWrapper from '@/components/PageWrapper';
import {
  Users, UserPlus, Crown, Edit3, Eye, MoreVertical, Mail,
  Activity, TrendingUp, FileText, Loader2, AlertCircle, XCircle,
  CheckCircle2, ArrowRight, Calendar, Clock, BarChart3, Award
} from 'lucide-react';
import { logger } from '@/lib/logger';

export default function TeamCollaborationPage() {
  const params = useParams();
  const router = useRouter();
  const vaultId = params.id as string;

  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [teamGraph, setTeamGraph] = useState<any>(null);
  const [teamActivity, setTeamActivity] = useState<any>(null);
  const [leaderboard, setLeaderboard] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'viewer' | 'editor'>('viewer');
  const [isInviting, setIsInviting] = useState(false);
  const [activeTab, setActiveTab] = useState<'members' | 'activity' | 'leaderboard'>('members');

  const loadTeamData = useCallback(async () => {
    try {
      setIsLoading(true);
      const [members, graph, activity, leader] = await Promise.all([
        getVaultMembers(vaultId).catch(() => ({ owner: null, members: [] })),
        getTeamGraph(vaultId).catch(() => null),
        getTeamActivity(vaultId, 30).catch(() => null),
        getTeamLeaderboard(vaultId).catch(() => null)
      ]);

      const allMembers = members.owner ? [members.owner, ...(members.members || [])] : members.members || [];
      setTeamMembers(allMembers);
      setTeamGraph(graph);
      setTeamActivity(activity);
      setLeaderboard(leader);
    } catch (error) {
      logger.error('Failed to load team data', error, { vaultId });
    } finally {
      setIsLoading(false);
    }
  }, [vaultId]);

  useEffect(() => {
    void loadTeamData();
  }, [loadTeamData]);

  const handleInvite = async () => {
    if (!inviteEmail.trim()) return;

    setIsInviting(true);
    try {
      await inviteToVault(vaultId, inviteEmail, inviteRole);
      setShowInviteModal(false);
      setInviteEmail('');
      setInviteRole('viewer');
      await loadTeamData();
    } catch (error) {
      logger.error('Failed to invite member', error, { vaultId, inviteEmail });
      alert('Failed to send invitation. Please try again.');
    } finally {
      setIsInviting(false);
    }
  };

  const handleUpdateRole = async (userId: string, newRole: string) => {
    try {
      await updateMemberRole(vaultId, userId, newRole);
      await loadTeamData();
    } catch (error) {
      logger.error('Failed to update role', error, { vaultId, memberId, newRole });
    }
  };

  const handleRemoveMember = async (userId: string) => {
    if (!confirm('Are you sure you want to remove this member?')) return;

    try {
      await removeMember(vaultId, userId);
      await loadTeamData();
    } catch (error) {
      logger.error('Failed to remove member', error, { vaultId, memberId });
    }
  };

  const getRoleIcon = (role: string) => {
    switch (role) {
      case 'owner':
        return <Crown className="w-4 h-4 text-yellow-500" />;
      case 'editor':
        return <Edit3 className="w-4 h-4 text-blue-500" />;
      case 'viewer':
        return <Eye className="w-4 h-4 text-muted-foreground" />;
      default:
        return null;
    }
  };

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'owner':
        return 'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-400 dark:border-amber-800';
      case 'editor':
        return 'bg-blue-100 text-blue-700 border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800';
      case 'viewer':
        return 'bg-muted text-muted-foreground border-border';
      default:
        return 'bg-muted text-muted-foreground';
    }
  };

  if (isLoading) {
    return (
      <PageWrapper vaultId={vaultId} title="Team" subtitle="Manage team collaboration">
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center">
            <Loader2 className="w-10 h-10 animate-spin text-primary mx-auto mb-4" />
            <p className="text-muted-foreground">Loading team data...</p>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      vaultId={vaultId}
      title="Team Collaboration"
      subtitle="Manage team members and track contributions"
      actions={
        <button
          onClick={() => setShowInviteModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors"
        >
          <UserPlus className="w-4 h-4" />
          Invite Member
        </button>
      }
    >
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Stats Overview */}
        {teamGraph && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 bg-card rounded-xl border border-border">
              <div className="flex items-center gap-2 mb-2">
                <Users className="w-5 h-5 text-primary" />
                <span className="text-sm text-muted-foreground">Members</span>
              </div>
              <p className="text-2xl font-bold text-foreground">{teamGraph.stats?.total_members || teamMembers.length}</p>
            </div>
            <div className="p-4 bg-card rounded-xl border border-border">
              <div className="flex items-center gap-2 mb-2">
                <FileText className="w-5 h-5 text-green-500" />
                <span className="text-sm text-muted-foreground">Documents</span>
              </div>
              <p className="text-2xl font-bold text-foreground">{teamGraph.stats?.total_documents || 0}</p>
            </div>
            <div className="p-4 bg-card rounded-xl border border-border">
              <div className="flex items-center gap-2 mb-2">
                <Activity className="w-5 h-5 text-blue-500" />
                <span className="text-sm text-muted-foreground">Total Words</span>
              </div>
              <p className="text-2xl font-bold text-foreground">
                {teamGraph.stats?.total_words?.toLocaleString() || '0'}
              </p>
            </div>
            <div className="p-4 bg-card rounded-xl border border-border">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-5 h-5 text-purple-500" />
                <span className="text-sm text-muted-foreground">Contributions</span>
              </div>
              <p className="text-2xl font-bold text-foreground">
                {teamActivity?.total_contributions || 0}
              </p>
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="flex items-center gap-2 border-b border-border">
          {(['members', 'activity', 'leaderboard'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === tab
                  ? 'border-primary text-primary'
                  : 'border-transparent text-muted-foreground hover:text-foreground'
              }`}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>

        {/* Members Tab */}
        {activeTab === 'members' && (
          <div className="space-y-4">
            {teamMembers.length > 0 ? (
              teamMembers.map((member) => (
                <div
                  key={member.user_id}
                  className="p-5 bg-card rounded-xl border border-border hover:shadow-md transition-shadow"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white font-semibold text-lg">
                        {member.name?.charAt(0).toUpperCase() || 'U'}
                      </div>
                      <div>
                        <div className="flex items-center gap-2 mb-1">
                          <h3 className="font-semibold text-foreground">{member.name || 'Unknown'}</h3>
                          {getRoleIcon(member.role)}
                        </div>
                        <p className="text-sm text-muted-foreground">{member.email}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className={`px-3 py-1 rounded-full text-xs font-medium border ${getRoleBadge(member.role)}`}>
                        {member.role}
                      </span>
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <FileText className="w-4 h-4" />
                        <span>{member.document_count} docs</span>
                      </div>
                      {member.role !== 'owner' && (
                        <div className="relative group">
                          <button aria-label={`Open actions for ${member.name || member.email}`} className="p-2.5 hover:bg-muted rounded-lg transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                            <MoreVertical className="w-4 h-4 text-muted-foreground" />
                          </button>
                          <div className="absolute right-0 mt-2 w-48 bg-card border border-border rounded-lg shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-[background-color,border-color,box-shadow,transform,opacity,color] z-10">
                            {member.role === 'viewer' && (
                              <button
                                onClick={() => handleUpdateRole(member.user_id, 'editor')}
                                className="w-full flex items-center gap-2 px-4 py-2.5 text-sm hover:bg-muted transition-colors text-left"
                              >
                                <Edit3 className="w-4 h-4" />
                                Make Editor
                              </button>
                            )}
                            {member.role === 'editor' && (
                              <button
                                onClick={() => handleUpdateRole(member.user_id, 'viewer')}
                                className="w-full flex items-center gap-2 px-4 py-2.5 text-sm hover:bg-muted transition-colors text-left"
                              >
                                <Eye className="w-4 h-4" />
                                Make Viewer
                              </button>
                            )}
                            <button
                              onClick={() => handleRemoveMember(member.user_id)}
                              className="w-full flex items-center gap-2 px-4 py-2.5 text-sm text-destructive hover:bg-destructive/10 transition-colors text-left"
                            >
                              <XCircle className="w-4 h-4" />
                              Remove
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-16 bg-card rounded-xl border border-border">
                <Users className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-xl font-semibold text-foreground mb-2">No Team Members Yet</h3>
                <p className="text-muted-foreground">
                  Invite team members to collaborate on this vault
                </p>
              </div>
            )}
          </div>
        )}

        {/* Activity Tab */}
        {activeTab === 'activity' && teamActivity && (
          <div className="space-y-4">
            {teamActivity.periods?.map((period: any, idx: number) => (
              <div key={idx} className="p-5 bg-card rounded-xl border border-border">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-muted-foreground" />
                    <h3 className="font-semibold text-foreground">{period.period}</h3>
                  </div>
                  <span className="text-sm text-muted-foreground">
                    {period.documents_added} documents added
                  </span>
                </div>
                <div className="space-y-2">
                  {period.activities?.slice(0, 5).map((activity: any, aidx: number) => (
                    <div key={aidx} className="flex items-start gap-3 p-3 bg-muted/50 rounded-lg">
                      <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white text-xs">
                        {activity.user_name?.charAt(0) || 'U'}
                      </div>
                      <div className="flex-1">
                        <p className="text-sm text-foreground">{activity.description}</p>
                        <p className="text-xs text-muted-foreground mt-1">{activity.timestamp}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Leaderboard Tab */}
        {activeTab === 'leaderboard' && leaderboard && (
          <div className="space-y-4">
            {leaderboard.rankings?.map((entry: any, idx: number) => (
              <div
                key={entry.user_id}
                className={`p-5 bg-card rounded-xl border border-border ${
                  idx < 3 ? 'border-l-4' : ''
                } ${
                  idx === 0 ? 'border-l-yellow-500' :
                  idx === 1 ? 'border-l-gray-400' :
                  idx === 2 ? 'border-l-orange-500' : ''
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white font-bold">
                      {idx + 1}
                    </div>
                    <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white font-semibold text-lg">
                      {entry.name?.charAt(0).toUpperCase() || 'U'}
                    </div>
                    <div>
                      <h3 className="font-semibold text-foreground">{entry.name}</h3>
                      <p className="text-sm text-muted-foreground">{entry.documents} documents</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="flex items-center gap-2">
                      <Award className="w-5 h-5 text-primary" />
                      <span className="text-2xl font-bold text-foreground">
                        {entry.contribution_percentage?.toFixed(0) || 0}%
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground">contribution</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Invite Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-card rounded-2xl border border-border shadow-xl max-w-md w-full p-6 animate-fade-in">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-foreground">Invite Team Member</h2>
              <button
                onClick={() => setShowInviteModal(false)}
                className="p-2.5 hover:bg-muted rounded-lg transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-foreground mb-1.5">
                  Email Address
                </label>
                <input
                  type="email"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="colleague@example.com"
                  className="input"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-foreground mb-1.5">
                  Role
                </label>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    onClick={() => setInviteRole('viewer')}
                    aria-pressed={inviteRole === 'viewer'}
                    className={`p-3 rounded-lg border transition-colors ${
                      inviteRole === 'viewer'
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border hover:bg-muted'
                    }`}
                  >
                    <Eye className="w-5 h-5 mx-auto mb-1" />
                    <div className="text-sm font-medium">Viewer</div>
                    <div className="text-xs text-muted-foreground">Can only view</div>
                  </button>
                  <button
                    onClick={() => setInviteRole('editor')}
                    aria-pressed={inviteRole === 'editor'}
                    className={`p-3 rounded-lg border transition-colors ${
                      inviteRole === 'editor'
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border hover:bg-muted'
                    }`}
                  >
                    <Edit3 className="w-5 h-5 mx-auto mb-1" />
                    <div className="text-sm font-medium">Editor</div>
                    <div className="text-xs text-muted-foreground">Can add & edit</div>
                  </button>
                </div>
              </div>
              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => setShowInviteModal(false)}
                  className="flex-1 px-4 py-2.5 bg-muted text-foreground rounded-xl hover:bg-accent transition-colors font-medium"
                >
                  Cancel
                </button>
                <button
                  onClick={handleInvite}
                  disabled={!inviteEmail.trim() || isInviting}
                  className="flex-1 px-4 py-2.5 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-[background-color,opacity] font-medium flex items-center justify-center gap-2"
                >
                  {isInviting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Sendingâ€¦
                    </>
                  ) : (
                    <>
                      <Mail className="w-4 h-4" />
                      Send Invite
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </PageWrapper>
  );
}

