import { describe, expect, it } from 'vitest';

import {
  safeJsonParse,
  sanitizeForStorage,
  sanitizeHtml,
  sanitizeUser,
} from './xss-prevention';

describe('xss-prevention', () => {
  it('sanitizes storage text without double-encoding normal characters', () => {
    expect(sanitizeForStorage('Tom & Jerry')).toBe('Tom & Jerry');
    expect(sanitizeForStorage('<strong>Alice</strong>')).toBe('Alice');
  });

  it('sanitizes user storage fields and blocks dangerous avatar URLs', () => {
    const sanitized = sanitizeUser({
      id: 'user-1',
      email: 'user@example.com',
      name: '<img src=x onerror=alert(1)>Alice',
      plan: 'free',
      avatar_url: 'javascript:alert(1)',
    });

    expect(sanitized.name).toBe('Alice');
    expect(sanitized.avatar_url).toBe('');
  });

  it('returns fallback for suspicious JSON payloads', () => {
    const fallback = null;
    expect(
      safeJsonParse('{"name":"<script>alert(1)</script>"}', fallback)
    ).toBe(fallback);
  });

  it('escapes html in sanitizeHtml fallback mode', () => {
    expect(sanitizeHtml('<img src=x onerror=alert(1)>')).toBe(
      '&lt;img src=x onerror=alert(1)&gt;'
    );
  });
});
