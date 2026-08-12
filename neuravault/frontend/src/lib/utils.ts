import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateStr: string, options?: Intl.DateTimeFormatOptions): string {
  if (!dateStr) return '';
  return new Date(dateStr).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    ...options,
  });
}

export function formatRelativeTime(dateStr: string): string {
  if (!dateStr) return '';
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const seconds = Math.floor(diff / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);

  if (days > 30) return formatDate(dateStr);
  if (days > 0) return `${days} day${days !== 1 ? 's' : ''} ago`;
  if (hours > 0) return `${hours} hour${hours !== 1 ? 's' : ''} ago`;
  if (minutes > 0) return `${minutes} minute${minutes !== 1 ? 's' : ''} ago`;
  return 'Just now';
}

export function formatNumber(num: number): string {
  if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(1)}M`;
  if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
  return num.toString();
}

export function truncate(str: string, length: number): string {
  if (str.length <= length) return str;
  return str.slice(0, length) + '...';
}

export function highlightMatches(text: string, query: string): string {
  if (!query.trim()) return text;
  const term = query.toLowerCase();
  const lowerText = text.toLowerCase();
  const parts: string[] = [];
  let lastIndex = 0;
  let index = lowerText.indexOf(term);
  while (index !== -1) {
    if (index > lastIndex) {
      parts.push(text.slice(lastIndex, index));
    }
    parts.push(
      `<mark class="bg-yellow-200 dark:bg-yellow-600 text-foreground rounded px-0.5">${text.slice(index, index + term.length)}</mark>`
    );
    lastIndex = index + term.length;
    index = lowerText.indexOf(term, lastIndex);
  }
  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts.length > 0 ? parts.join('') : text;
}

export function getSourceIcon(sourceType: string): string {
  const icons: Record<string, string> = {
    pdf: '📄',
    url: '🔗',
    note: '📝',
    audio: '🎧',
    video: '🎬',
    email: '📧',
    image: '🖼️',
  };
  return icons[sourceType] || '📄';
}

export function getStatusColor(status: string): { bg: string; text: string } {
  const colors: Record<string, { bg: string; text: string }> = {
    ready: { bg: 'bg-green-100', text: 'text-green-700' },
    processing: { bg: 'bg-yellow-100', text: 'text-yellow-700' },
    pending: { bg: 'bg-muted', text: 'text-muted-foreground' },
    failed: { bg: 'bg-red-100', text: 'text-red-700' },
  };
  return colors[status] || colors.pending;
}

export function debounce<T extends (...args: unknown[]) => unknown>(
  fn: T,
  delay: number
): (...args: Parameters<T>) => void {
  let timeoutId: ReturnType<typeof setTimeout>;
  return (...args: Parameters<T>) => {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => fn(...args), delay);
  };
}

export function similarityToPercent(score: number): string {
  return `${Math.round(score * 100)}%`;
}

export function getSimilarityLabel(score: number): string {
  if (score >= 0.9) return 'Excellent match';
  if (score >= 0.8) return 'Strong match';
  if (score >= 0.7) return 'Good match';
  return 'Partial match';
}
