/**
 * Neuravault API Client with Enhanced Security
 *
 * Security features:
 * - Uses HttpOnly cookies for token storage (prevents XSS token theft)
 * - CSRF token support for state-changing operations
 * - Proper error handling with generic messages
 */

import { logger } from './logger';
import { safeJsonParse, sanitizeUser } from './xss-prevention';

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000';

export interface User {
  id: string;
  email: string;
  name: string | null;
  plan: string;
  avatar_url?: string | null;
  created_at?: string | null;
  is_verified?: boolean;
}

export interface AuthResponse {
  access_token: string;
  user: User;
}

export interface UserProfile extends User {
  avatar_url?: string | null;
  created_at?: string | null;
  is_verified?: boolean;
}

export interface UserStats {
  total_vaults: number;
  shared_vaults: number;
  total_documents: number;
  total_words: number;
  storage_used_mb: number;
}

export interface GmailStatus {
  connected: boolean;
  email: string | null;
}

export interface GmailEmail {
  id: string;
  gmail_id: string;
  subject: string;
  from: string;
  to: string;
  date: string;
  snippet: string;
  body?: string;
}

/**
 * Get CSRF token from cookie.
 * CSRF token is stored in a non-HttpOnly cookie so JS can read it.
 */
function getCsrfToken(): string | null {
  if (typeof document === 'undefined') return null;
  const match = document.cookie.match(/csrf_token=([^;]+)/);
  return match ? match[1] : null;
}

function clearStoredAuthState(): void {
  if (typeof window === 'undefined') return;
  localStorage.removeItem('token');
  localStorage.removeItem('user');
  localStorage.removeItem('userVaults');
}

async function clearSensitiveClientCaches(): Promise<void> {
  if (typeof window === 'undefined') return;

  if ('caches' in window) {
    const cacheNames = await caches.keys();
    await Promise.all(
      cacheNames
        .filter((name) => name.startsWith('neuravault-runtime'))
        .map((name) => caches.delete(name))
    );
  }

  if (navigator.serviceWorker?.controller) {
    navigator.serviceWorker.controller.postMessage({ type: 'CLEAR_AUTH_CACHES' });
  }
}

/**
 * Get auth headers for API requests.
 * Includes CSRF token for state-changing operations.
 */
function getAuthHeaders(method?: string): HeadersInit {
  const headers: HeadersInit = { 'Content-Type': 'application/json' };
  
  // Add CSRF token for state-changing requests
  if (method && ['POST', 'PUT', 'DELETE', 'PATCH'].includes(method.toUpperCase())) {
    const csrfToken = getCsrfToken();
    if (csrfToken) {
      headers['X-CSRF-Token'] = csrfToken;
    }
  }
  
  return headers;
}

function getMultipartAuthHeaders(method?: string): HeadersInit {
  const headers: Record<string, string> = {};
  
  // Add CSRF token for state-changing requests
  if (method && ['POST', 'PUT', 'DELETE', 'PATCH'].includes(method.toUpperCase())) {
    const csrfToken = getCsrfToken();
    if (csrfToken) {
      headers['X-CSRF-Token'] = csrfToken;
    }
  }
  
  return headers;
}

async function parseJsonResponse<T>(response: Response, fallbackMessage: string): Promise<T> {
  try {
    // Handle 401 — session expired or token invalid
    if (response.status === 401) {
      clearStoredAuthState();
      await clearSensitiveClientCaches();
      if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
        window.location.href = '/login';
      }
      throw new Error('Session expired. Please log in again.');
    }

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      // Return generic error message to prevent information disclosure
      const detail = data && typeof data === 'object' ? (data as { detail?: string }).detail : undefined;
      throw new Error(detail || fallbackMessage);
    }
    return data as T;
  } catch (error) {
    throw error;
  }
}

export function getCurrentUser(): User | null {
  if (typeof window === 'undefined') return null;
  const userStr = localStorage.getItem('user');
  if (!userStr) return null;

  const user = safeJsonParse<User | null>(userStr, null);
  return user ? sanitizeUser(user) : null;
}

export function setCurrentUser(user: User | null): void {
  if (typeof window === 'undefined') return;
  if (user) {
    localStorage.setItem('user', JSON.stringify(sanitizeUser(user)));
  } else {
    clearStoredAuthState();
  }
}

export async function getCurrentProfile(): Promise<UserProfile> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',  // Important: include cookies
  });
  const data = await parseJsonResponse<UserProfile>(response, 'Failed to load profile');
  setCurrentUser(data);
  return data;
}

export async function getProfileStats(): Promise<UserStats> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/stats`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse<UserStats>(response, 'Failed to load profile stats');
}

export function isAuthenticated(): boolean {
  return getCurrentUser() !== null;
}

export async function login(email: string, password: string, otpCode?: string): Promise<AuthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',  // Important: include cookies
    body: JSON.stringify({ email, password, otp_code: otpCode || undefined }),
  });
  
  const data = await parseJsonResponse<AuthResponse>(response, 'Login failed');
  
  // Store user data locally for quick access
  setCurrentUser(data.user);
  
  return data;
}

export async function register(email: string, password: string, name?: string): Promise<AuthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ email, password, name }),
  });
  
  const data = await parseJsonResponse<AuthResponse>(response, 'Registration failed');
  setCurrentUser(data.user);
  
  return data;
}

export async function logout(): Promise<void> {
  try {
    await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
      method: 'POST',
      headers: getAuthHeaders('POST'),
      credentials: 'include',
    });
  } finally {
    clearStoredAuthState();
    await clearSensitiveClientCaches();
  }
}

export async function logoutAllDevices(): Promise<void> {
  try {
    await fetch(`${API_BASE_URL}/api/v1/auth/logout-all`, {
      method: 'POST',
      headers: getAuthHeaders('POST'),
      credentials: 'include',
    });
  } finally {
    clearStoredAuthState();
    await clearSensitiveClientCaches();
  }
}

export interface SearchResult {
  chunk_id: string;
  document_id: string;
  document_title: string;
  content: string;
  source_type: string;
  similarity: number;
}

export interface Document {
  id: string;
  title: string;
  source_type: string;
  status: string;
  created_at: string;
  word_count?: number;
}

export interface Vault {
  id: string;
  name: string;
  description?: string;
  is_shared: boolean;
}

export interface AccessibleVault {
  vault_id: string;
  vault_name: string;
  description?: string | null;
  role: string;
  is_owner: boolean;
  is_shared: boolean;
  created_at?: string | null;
  document_count?: number;
  member_count?: number;
  last_activity?: string | null;
}

export interface DashboardActivity {
  id: string;
  type: string;
  title: string;
  description: string;
  vault_name: string;
  vault_id: string;
  timestamp?: string | null;
  user?: string;
}

export interface DashboardSummaryStats {
  total_vaults: number;
  total_documents: number;
  storage_used_mb: number;
  active_members: number;
  pending_tasks: number;
  contradictions: number;
}

export interface DashboardSummary {
  vaults: AccessibleVault[];
  stats: DashboardSummaryStats;
  recent_activity: DashboardActivity[];
}

function normalizeDocument(document: Document): Document {
  return {
    ...document,
    source_type: document.source_type?.toLowerCase?.() ?? document.source_type,
    status: document.status?.toLowerCase?.() ?? document.status,
  };
}

export async function searchVault(
  query: string,
  vaultId: string,
  topK: number = 10
): Promise<SearchResult[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/search`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ query, vault_id: vaultId, top_k: topK }),
  });
  const data = await parseJsonResponse<{ results?: SearchResult[] }>(response, 'Search failed');
  return data.results || [];
}

export async function uploadDocument(
  file: File,
  vaultId: string
): Promise<{ document_id: string; status: string }> {
  const formData = new FormData();
  formData.append('file', file);

  const url = new URL(`${API_BASE_URL}/api/v1/documents/upload`);
  url.searchParams.set('vault_id', vaultId);

  const response = await fetch(url.toString(), {
    method: 'POST',
    headers: getMultipartAuthHeaders('POST'),
    credentials: 'include',
    body: formData,
  });
  return parseJsonResponse(response, 'Failed to upload document');
}

export async function createNote(
  content: string,
  title: string,
  vaultId: string
): Promise<{ document_id: string; status: string }> {
  const formData = new FormData();
  formData.append('content', content);
  formData.append('title', title);

  const url = new URL(`${API_BASE_URL}/api/v1/documents/note`);
  url.searchParams.set('vault_id', vaultId);

  const response = await fetch(url.toString(), {
    method: 'POST',
    headers: getMultipartAuthHeaders('POST'),
    credentials: 'include',
    body: formData,
  });
  return parseJsonResponse(response, 'Failed to create note');
}

export async function listDocuments(
  vaultId: string,
  status?: string
): Promise<Document[]> {
  const url = new URL(`${API_BASE_URL}/api/v1/documents`);
  url.searchParams.set('vault_id', vaultId);
  if (status) url.searchParams.set('status', status);

  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ documents?: Document[] }>(response, 'Failed to list documents');
  return (data.documents || []).map(normalizeDocument);
}

export async function getDocument(documentId: string): Promise<Document> {
  const response = await fetch(`${API_BASE_URL}/api/v1/documents/${documentId}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<Document>(response, 'Failed to fetch document');
  return normalizeDocument(data);
}

export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/documents/${documentId}`, {
    method: 'DELETE',
    headers: getAuthHeaders('DELETE'),
    credentials: 'include',
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error((data as { detail?: string }).detail || 'Failed to delete document');
  }
}

// Bulk Operations
export interface BulkOperationResponse {
  success: boolean;
  processed: number;
  failed: number;
  errors?: Array<{ document_id: string; error: string }>;
  message: string;
}

export async function bulkDeleteDocuments(documentIds: string[]): Promise<BulkOperationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/documents/bulk/delete`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ document_ids: documentIds }),
  });
  return parseJsonResponse(response, 'Failed to delete documents');
}

export async function bulkTagDocuments(documentIds: string[], tags: string[]): Promise<BulkOperationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/documents/bulk/tag`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ document_ids: documentIds, tags }),
  });
  return parseJsonResponse(response, 'Failed to tag documents');
}

export async function bulkExportDocuments(documentIds: string[], format: 'json' | 'csv' | 'markdown' = 'json'): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/api/v1/documents/bulk/export`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ document_ids: documentIds, format }),
  });

  if (!response.ok) {
    throw new Error('Failed to export documents');
  }

  return response.blob();
}


export async function getRelatedDocuments(
  documentId: string,
  vaultId: string,
  topK: number = 5
): Promise<Document[]> {
  const url = new URL(`${API_BASE_URL}/api/v1/documents/${documentId}/related`);
  url.searchParams.set('vault_id', vaultId);
  url.searchParams.set('top_k', topK.toString());

  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ related_documents?: Document[] }>(response, 'Failed to fetch related documents');
  return data.related_documents || [];
}

export async function createVault(
  name: string,
  description?: string
): Promise<Vault> {
  const response = await fetch(`${API_BASE_URL}/api/v1/vaults`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ name, description }),
  });
  return parseJsonResponse(response, 'Failed to create vault');
}

export async function listUserVaults(): Promise<Vault[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/vaults/me`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ vaults?: Vault[] }>(response, 'Failed to list vaults');
  return data.vaults || [];
}

export async function getKnowledgeGraph(vaultId: string): Promise<{
  nodes: Array<{ id: string; title: string; source_type: string }>;
  links: Array<{ source: string; target: string; value: number }>;
}> {
  const response = await fetch(`${API_BASE_URL}/api/v1/graph/${vaultId}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to fetch knowledge graph');
}

export async function sendMessage(
  sessionId: string,
  content: string,
  stream: boolean = false,
  onChunk?: (chunk: string) => void
): Promise<{ message_id: string; content: string; sources: any[] }> {
  if (stream) {
    return streamMessage(sessionId, content, onChunk);
  }

  const response = await fetch(`${API_BASE_URL}/api/v1/chat/sessions/${sessionId}/message`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ content, stream: false }),
  });
  return parseJsonResponse(response, 'Failed to send message');
}

async function streamMessage(
  sessionId: string,
  content: string,
  onChunk?: (chunk: string) => void
): Promise<{ message_id: string; content: string; sources: any[] }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/chat/sessions/${sessionId}/message`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ content, stream: true }),
  });

  const reader = response.body?.getReader();
  const decoder = new TextDecoder();
  let fullContent = '';
  let messageId = '';

  if (!reader) {
    throw new Error('No response body');
  }

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.type === 'content' && onChunk) {
            fullContent += data.content;
            onChunk(fullContent);
          } else if (data.type === 'done') {
            messageId = data.message_id;
          }
        } catch (e) {
          logger.error('Failed to parse SSE data', e);
        }
      }
    }
  }

  return { message_id: messageId, content: fullContent, sources: [] };
}

export async function createChatSession(vaultId: string): Promise<{ session_id: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/chat/sessions`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ vault_id: vaultId }),
  });
  return parseJsonResponse(response, 'Failed to create chat session');
}

export async function autoGenerateTags(
  vaultId: string,
  nClusters: number = 20
): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/v1/tags/auto-generate`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ vault_id: vaultId, n_clusters: nClusters }),
  });
  return parseJsonResponse(response, 'Failed to generate tags');
}

export async function getDocumentChunks(documentId: string): Promise<{ chunks: any[] }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/documents/${documentId}/chunks`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to fetch document chunks');
}

// Timeline / Topic Evolution API
export interface TimelinePeriod {
  period: string;
  start_date: string;
  end_date: string;
  document_count: number;
  topics: {
    topic_id: number;
    topic: string;
    keywords: string[];
    document_count: number;
    documents: {
      id: string;
      title: string;
      source_type: string;
    }[];
  }[];
}

export interface TopicShift {
  from_period: string;
  to_period: string;
  emerging_topics: string[];
  declining_topics: string[];
  significance: number;
}

export interface TimelineData {
  timeline: TimelinePeriod[];
  topic_shifts: TopicShift[];
  summary: string;
}

export async function getTopicTimeline(
  vaultId: string,
  periods: number = 6
): Promise<TimelineData> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/timeline/vault/${vaultId}?periods=${periods}`,
    {
      headers: getAuthHeaders('GET'),
      credentials: 'include',
    }
  );
  return parseJsonResponse<TimelineData>(response, 'Failed to fetch timeline');
}

export async function getTopicDrift(vaultId: string): Promise<{
  drift_score: number;
  assessment: string;
  early_topics: Record<string, number>;
  late_topics: Record<string, number>;
}> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/timeline/vault/${vaultId}/drift`,
    {
      headers: getAuthHeaders('GET'),
      credentials: 'include',
    }
  );
  return parseJsonResponse(response, 'Failed to fetch topic drift');
}

// Contradictions API
export interface Contradiction {
  document1: {
    id: string;
    title: string;
    content_preview: string;
  };
  document2: {
    id: string;
    title: string;
    content_preview: string;
  };
  similarity: number;
  contradiction_score: number;
  explanation: string;
}

export async function getContradictions(
  vaultId: string,
  minSimilarity: number = 0.6,
  maxSimilarity: number = 0.85
): Promise<{ contradictions: Contradiction[]; total: number }> {
  const url = new URL(`${API_BASE_URL}/api/v1/contradictions/vault/${vaultId}`);
  url.searchParams.set('min_similarity', minSimilarity.toString());
  url.searchParams.set('max_similarity', maxSimilarity.toString());

  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse<{ contradictions: Contradiction[]; total: number }>(response, 'Failed to fetch contradictions');
}

export async function getDocumentContradictions(
  documentId: string,
  vaultId: string
): Promise<{ document_id: string; contradictions: Contradiction[]; total: number }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/contradictions/document/${documentId}?vault_id=${vaultId}`,
    {
      headers: getAuthHeaders('GET'),
      credentials: 'include',
    }
  );
  return parseJsonResponse(response, 'Failed to fetch document contradictions');
}

export async function getNotifications(
  vaultId: string,
  limit: number = 10
): Promise<{ notifications: any[]; total: number; has_notifications: boolean }> {
  const url = new URL(`${API_BASE_URL}/api/v1/notifications/vault/${vaultId}`);
  url.searchParams.set('limit', limit.toString());
  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to fetch notifications');
}

export async function getDigestPreview(
  vaultId: string,
  periodDays: number = 7
): Promise<any> {
  const url = new URL(`${API_BASE_URL}/api/v1/notifications/vault/${vaultId}/digest`);
  url.searchParams.set('period_days', periodDays.toString());
  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to fetch digest preview');
}

// WebClip API
export async function webClip(
  url: string,
  vaultId: string,
  title?: string,
  selectedText?: string,
  isFullPage: boolean = true
): Promise<{ id: string; url: string; title: string; status: string; message: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/webclip`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ 
      url, 
      vault_id: vaultId, 
      title, 
      selected_text: selectedText,
      is_full_page: isFullPage 
    }),
  });
  return parseJsonResponse(response, 'Failed to create web clip');
}

export async function previewWebClip(url: string): Promise<{
  title: string;
  description: string;
  content_preview: string;
  url: string;
  content_length: number;
}> {
  const response = await fetch(`${API_BASE_URL}/api/v1/webclip/preview?url=${encodeURIComponent(url)}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to preview web clip');
}

// Gmail Integration API
export async function gmailGetStatus(): Promise<{ connected: boolean; email: string | null }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/gmail/status`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to get Gmail status');
}

export async function gmailGetAuthUrl(): Promise<{ authorization_url: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/gmail/connect`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to get Gmail auth URL');
}

export async function gmailDisconnect(): Promise<{ status?: string; message?: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/gmail/disconnect`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to disconnect Gmail');
}

// Team & Collaboration API
export async function getAccessibleVaults(): Promise<AccessibleVault[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/vaults/accessible`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ vaults?: AccessibleVault[] }>(response, 'Failed to get accessible vaults');
  return data.vaults || [];
}

export async function getDashboardSummary(): Promise<DashboardSummary> {
  const response = await fetch(`${API_BASE_URL}/api/v1/vaults/dashboard`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse<DashboardSummary>(response, 'Failed to load dashboard summary');
}

export async function getTeamActivity(vaultId: string, days: number = 20): Promise<any> {
  const url = new URL(`${API_BASE_URL}/api/v1/team/vault/${vaultId}/activity`);
  url.searchParams.set('days', days.toString());
  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to get team activity');
}

// Profile Update API
export async function updateProfile(updates: { name?: string; avatar_url?: string }): Promise<UserProfile> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/profile`, {
    method: 'PUT',
    headers: getAuthHeaders('PUT'),
    credentials: 'include',
    body: JSON.stringify(updates),
  });
  return parseJsonResponse(response, 'Failed to update profile');
}

// Gmail API
export async function gmailFetchEmails(maxResults?: number, daysBack?: number): Promise<{ emails: GmailEmail[]; total: number }> {
  const url = new URL(`${API_BASE_URL}/api/v1/gmail/emails`);
  if (maxResults) url.searchParams.set('max_results', maxResults.toString());
  if (daysBack) url.searchParams.set('days_back', daysBack.toString());
  const response = await fetch(url.toString(), {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to fetch emails');
}

export async function gmailIngestEmails(vaultId: string, emailIds: string[]): Promise<{ documents_created: number }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/gmail/ingest`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ vault_id: vaultId, gmail_ids: emailIds }),
  });
  return parseJsonResponse(response, 'Failed to ingest emails');
}

export async function exportUserData(format: 'json' | 'csv'): Promise<{ blob: Blob; filename: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/export?format=${format}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<any>(response, 'Failed to export data');

  if (format === 'csv') {
    return {
      blob: new Blob([data.content || ''], { type: data.content_type || 'text/csv' }),
      filename: data.filename || 'neuravault-export.csv',
    };
  }

  return {
    blob: new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
    filename: `neuravault-export-${new Date().toISOString().slice(0, 10)}.json`,
  };
}

export async function deleteAccount(confirmEmail: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/account`, {
    method: 'DELETE',
    headers: getAuthHeaders('DELETE'),
    credentials: 'include',
    body: JSON.stringify({ confirm_email: confirmEmail }),
  });

  await parseJsonResponse(response, 'Failed to delete account');
  clearStoredAuthState();
  await clearSensitiveClientCaches();
}

export async function createSubscriptionCheckout(
  plan: 'pro' | 'team',
  returnPath: string = '/settings'
): Promise<{ checkout_url: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/subscriptions/checkout`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ plan, return_path: returnPath }),
  });
  return parseJsonResponse(response, 'Failed to start checkout');
}

export async function createBillingPortalSession(
  returnPath: string = '/settings'
): Promise<{ portal_url: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/subscriptions/portal`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ return_path: returnPath }),
  });
  return parseJsonResponse(response, 'Failed to open billing portal');
}

// Ingestion API
export async function ingestFromUrl(vaultId: string, url: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/webclip/ingest`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ vault_id: vaultId, url }),
  });
  await parseJsonResponse(response, 'Failed to ingest from URL');
}

// Collaboration API
export async function getVaultMembers(vaultId: string): Promise<any[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/collaboration/vaults/${vaultId}/members`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ members?: any[] }>(response, 'Failed to get vault members');
  return data.members || [];
}

export async function inviteToVault(vaultId: string, email: string, role: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/collaboration/vaults/${vaultId}/invite`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ email, role }),
  });
  await parseJsonResponse(response, 'Failed to invite member');
}

export async function removeMember(vaultId: string, userId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/collaboration/vaults/${vaultId}/members/${userId}`, {
    method: 'DELETE',
    headers: getAuthHeaders('DELETE'),
    credentials: 'include',
  });
  await parseJsonResponse(response, 'Failed to remove member');
}

export async function updateMemberRole(vaultId: string, userId: string, role: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/collaboration/vaults/${vaultId}/members/${userId}/role`, {
    method: 'PUT',
    headers: getAuthHeaders('PUT'),
    credentials: 'include',
    body: JSON.stringify({ role }),
  });
  await parseJsonResponse(response, 'Failed to update member role');
}

// Tags API
export async function getVaultTags(vaultId: string): Promise<any[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/tags/vault/${vaultId}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ tags?: any[] }>(response, 'Failed to get tags');
  return data.tags || [];
}

export async function createTag(vaultId: string, name: string, color?: string): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/v1/tags`, {
    method: 'POST',
    headers: getAuthHeaders('POST'),
    credentials: 'include',
    body: JSON.stringify({ vault_id: vaultId, name, color }),
  });
  return parseJsonResponse(response, 'Failed to create tag');
}

export async function deleteTag(tagId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/tags/${tagId}`, {
    method: 'DELETE',
    headers: getAuthHeaders('DELETE'),
    credentials: 'include',
  });
  await parseJsonResponse(response, 'Failed to delete tag');
}

// Team API
export async function getTeamGraph(vaultId: string): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/v1/team/graph/${vaultId}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  return parseJsonResponse(response, 'Failed to get team graph');
}

export async function getTeamLeaderboard(vaultId: string): Promise<any[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/team/leaderboard/${vaultId}`, {
    headers: getAuthHeaders('GET'),
    credentials: 'include',
  });
  const data = await parseJsonResponse<{ leaderboard?: any[] }>(response, 'Failed to get leaderboard');
  return data.leaderboard || [];
}
