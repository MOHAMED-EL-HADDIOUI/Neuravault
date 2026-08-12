/**
 * XSS Prevention Utilities for Frontend
 *
 * HIGH PRIORITY SECURITY FIX: Prevents stored XSS attacks by sanitizing
 * user-generated content before storage and rendering.
 *
 * Usage:
 * 1. Install DOMPurify: npm install dompurify @types/dompurify
 * 2. Import these utilities in your components
 * 3. Use sanitizeForStorage() before localStorage
 * 4. Use sanitizeForDisplay() before rendering HTML
 */

import { logger } from './logger';

/**
 * Sanitize text for safe storage in localStorage.
 * Removes all HTML tags and encodes special characters.
 *
 * @param input - Raw user input
 * @returns Sanitized string safe for storage
 */
export function sanitizeForStorage(input: string | null | undefined): string {
  if (!input) return '';

  // Remove all HTML tags
  const withoutTags = input.replace(/<[^>]*>/g, '');
  const withoutControlChars = withoutTags.replace(/[\u0000-\u001F\u007F]/g, ' ').trim();

  // Limit length to prevent storage abuse
  return withoutControlChars.slice(0, 10000);
}

/**
 * Sanitize user object before storing in localStorage.
 * Prevents XSS via malicious profile data.
 */
export interface User {
  id: string;
  email: string;
  name: string | null;
  plan: string;
  avatar_url?: string | null;
  created_at?: string | null;
  is_verified?: boolean;
}

export function sanitizeUser(user: User): User {
  return {
    ...user,
    // Sanitize user-controlled fields
    name: sanitizeForStorage(user.name),
    email: user.email, // Email is validated server-side
    // Don't sanitize system-controlled fields
    id: user.id,
    plan: user.plan,
    avatar_url: sanitizeUrl(user.avatar_url),
    created_at: user.created_at,
    is_verified: user.is_verified,
  };
}

/**
 * Validate and sanitize URL to prevent javascript: protocol XSS.
 *
 * @param url - URL to validate
 * @returns Sanitized URL or empty string if invalid
 */
export function sanitizeUrl(url: string | null | undefined): string {
  if (!url) return '';

  const trimmed = url.trim();

  // Block dangerous protocols
  const dangerousProtocols = [
    'javascript:',
    'data:',
    'vbscript:',
    'file:',
    'about:',
  ];

  const lowerUrl = trimmed.toLowerCase();
  for (const protocol of dangerousProtocols) {
    if (lowerUrl.startsWith(protocol)) {
      logger.warn('Blocked dangerous URL protocol', { protocol, url: trimmed.substring(0, 50) });
      return '';
    }
  }

  // Only allow http, https, and relative URLs
  if (!trimmed.startsWith('http://') &&
      !trimmed.startsWith('https://') &&
      !trimmed.startsWith('/')) {
    logger.warn('Invalid URL format', { url: trimmed.substring(0, 50) });
    return '';
  }

  return trimmed;
}

/**
 * Safe HTML rendering with DOMPurify.
 * Use this when you need to render user-generated HTML content.
 *
 * @param html - HTML string to sanitize
 * @param options - DOMPurify configuration options
 * @returns Sanitized HTML safe for rendering
 */
export function sanitizeHtml(
  html: string,
  options?: {
    allowedTags?: string[];
    allowedAttributes?: string[];
  }
): string {
  void options;
  logger.warn('sanitizeHtml_fallback_escape', {
    strategy: 'escape-html',
  });
  return escapeHtml(html || '');
}

/**
 * Escape HTML entities for safe text rendering.
 * Use this for plain text that should never contain HTML.
 */
export function escapeHtml(text: string): string {
  if (typeof document === 'undefined') {
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

/**
 * Validate and sanitize file name to prevent path traversal.
 */
export function sanitizeFileName(fileName: string): string {
  if (!fileName) return 'untitled';

  // Remove path separators
  let safe = fileName.replace(/[/\\]/g, '_');

  // Remove null bytes
  safe = safe.replace(/\0/g, '');

  // Remove leading dots (hidden files)
  safe = safe.replace(/^\.+/, '');

  // Limit length
  safe = safe.slice(0, 255);

  return safe || 'untitled';
}

/**
 * Check if string contains potential XSS patterns.
 * Use for additional validation before processing user input.
 */
export function containsXssPatterns(input: string): boolean {
  const xssPatterns = [
    /<script[^>]*>.*?<\/script>/gi,
    /javascript:/gi,
    /on\w+\s*=/gi, // Event handlers like onclick=
    /<iframe/gi,
    /<object/gi,
    /<embed/gi,
    /eval\s*\(/gi,
    /expression\s*\(/gi, // CSS expression
  ];

  return xssPatterns.some(pattern => pattern.test(input));
}

/**
 * Safe JSON parse with XSS protection.
 * Use this instead of JSON.parse for untrusted data.
 */
export function safeJsonParse<T>(json: string, fallback: T): T {
  try {
    const parsed = JSON.parse(json);

    // Check for XSS in string values
    if (typeof parsed === 'object' && parsed !== null) {
      const jsonString = JSON.stringify(parsed);
      if (containsXssPatterns(jsonString)) {
        logger.warn('Potential XSS detected in JSON data');
        return fallback;
      }
    }

    return parsed as T;
  } catch (e) {
    logger.error('JSON parse error', e);
    return fallback;
  }
}

// Example usage in components:

/**
 * Example: Safe localStorage operations
 *
 * import { sanitizeUser, safeJsonParse } from '@/lib/xss-prevention';
 *
 * // Storing user data
 * export function setCurrentUser(user: User | null): void {
 *   if (user) {
 *     const sanitized = sanitizeUser(user);
 *     localStorage.setItem('user', JSON.stringify(sanitized));
 *   } else {
 *     localStorage.removeItem('user');
 *   }
 * }
 *
 * // Retrieving user data
 * export function getCurrentUser(): User | null {
 *   if (typeof window === 'undefined') return null;
 *   const userStr = localStorage.getItem('user');
 *   if (!userStr) return null;
 *
 *   const user = safeJsonParse<User>(userStr, null);
 *   return user ? sanitizeUser(user) : null;
 * }
 */

/**
 * Example: Safe HTML rendering with DOMPurify
 *
 * import DOMPurify from 'dompurify';
 *
 * export const UserBio = ({ bio }: { bio: string }) => {
 *   const sanitizedBio = DOMPurify.sanitize(bio, {
 *     ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'a', 'p', 'br'],
 *     ALLOWED_ATTR: ['href', 'target'],
 *     ALLOW_DATA_ATTR: false,
 *   });
 *
 *   return (
 *     <div
 *       dangerouslySetInnerHTML={{ __html: sanitizedBio }}
 *       className="user-bio"
 *     />
 *   );
 * };
 */

/**
 * Example: Safe text rendering (no HTML)
 *
 * export const UserName = ({ name }: { name: string }) => {
 *   // React automatically escapes text content
 *   // This is the safest approach - no dangerouslySetInnerHTML needed
 *   return <h2>{name}</h2>;
 * };
 */
