export interface DocumentChunk {
  id: string;
  document_id: string;
  content: string;
  chunk_index: number;
  token_count: number;
  created_at: string;
}

export interface GraphNode {
  id: string;
  title: string;
  source_type: string;
  group?: number;
}

export interface GraphLink {
  source: string;
  target: string;
  value: number;
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

export interface SourceCitation {
  document_id: string;
  document_title: string;
  chunk_id: string;
  excerpt: string;
  similarity?: number;
}

export interface Contradiction {
  id: string;
  document_a_id: string;
  document_b_id: string;
  claim_a: string;
  claim_b: string;
  severity: 'low' | 'medium' | 'high';
  created_at: string;
}

export interface TopicDrift {
  current_topics: string[];
  previous_topics: string[];
  drift_score: number;
  summary: string;
}

export interface DigestPreview {
  period: string;
  total_documents: number;
  new_documents: string[];
  top_topics: string[];
  ai_insights: string[];
  forgotten_notes: Array<{ id: string; title: string; last_viewed: string }>;
}

export interface SearchFilters {
  source_type?: string[];
  date_from?: string;
  date_to?: string;
  tags?: string[];
  vault_id?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export type SourceType = 'pdf' | 'docx' | 'txt' | 'md' | 'url' | 'email' | 'audio' | 'video' | 'image' | 'note';
export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed';
export type PlanType = 'free' | 'pro' | 'team';
export type MemberRole = 'owner' | 'editor' | 'viewer';
