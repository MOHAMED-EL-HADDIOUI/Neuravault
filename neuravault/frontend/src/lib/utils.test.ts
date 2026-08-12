import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import {
  cn,
  formatDate,
  formatRelativeTime,
  formatNumber,
  truncate,
  highlightMatches,
  getSourceIcon,
  getStatusColor,
  debounce,
  similarityToPercent,
  getSimilarityLabel,
} from './utils';

describe('utils', () => {
  describe('cn', () => {
    it('merges class names', () => {
      expect(cn('foo', 'bar')).toBe('foo bar');
    });

    it('handles conditional classes', () => {
      expect(cn('foo', false && 'bar', 'baz')).toBe('foo baz');
    });

    it('merges tailwind classes correctly', () => {
      expect(cn('px-2 py-1', 'px-4')).toBe('py-1 px-4');
    });
  });

  describe('formatDate', () => {
    it('formats date string', () => {
      const result = formatDate('2024-01-15T10:30:00Z');
      expect(result).toMatch(/Jan 15, 2024/);
    });

    it('returns empty string for empty input', () => {
      expect(formatDate('')).toBe('');
    });

    it('accepts custom options', () => {
      const result = formatDate('2024-01-15T10:30:00Z', { month: 'long' });
      expect(result).toMatch(/January/);
    });
  });

  describe('formatRelativeTime', () => {
    beforeEach(() => {
      vi.useFakeTimers();
      vi.setSystemTime(new Date('2024-01-15T12:00:00Z'));
    });

    afterEach(() => {
      vi.useRealTimers();
    });

    it('returns "Just now" for recent times', () => {
      const result = formatRelativeTime('2024-01-15T11:59:30Z');
      expect(result).toBe('Just now');
    });

    it('returns minutes ago', () => {
      const result = formatRelativeTime('2024-01-15T11:30:00Z');
      expect(result).toBe('30 minutes ago');
    });

    it('returns hours ago', () => {
      const result = formatRelativeTime('2024-01-15T10:00:00Z');
      expect(result).toBe('2 hours ago');
    });

    it('returns days ago', () => {
      const result = formatRelativeTime('2024-01-13T12:00:00Z');
      expect(result).toBe('2 days ago');
    });

    it('returns formatted date for old dates', () => {
      const result = formatRelativeTime('2023-11-01T12:00:00Z');
      expect(result).toMatch(/Nov/);
    });

    it('returns empty string for empty input', () => {
      expect(formatRelativeTime('')).toBe('');
    });
  });

  describe('formatNumber', () => {
    it('formats millions', () => {
      expect(formatNumber(1_500_000)).toBe('1.5M');
    });

    it('formats thousands', () => {
      expect(formatNumber(1_500)).toBe('1.5K');
    });

    it('returns number as string for small numbers', () => {
      expect(formatNumber(500)).toBe('500');
    });

    it('handles zero', () => {
      expect(formatNumber(0)).toBe('0');
    });
  });

  describe('truncate', () => {
    it('truncates long strings', () => {
      expect(truncate('Hello World', 5)).toBe('Hello...');
    });

    it('returns original string if shorter than limit', () => {
      expect(truncate('Hello', 10)).toBe('Hello');
    });

    it('returns original string if equal to limit', () => {
      expect(truncate('Hello', 5)).toBe('Hello');
    });
  });

  describe('highlightMatches', () => {
    it('highlights matching text', () => {
      const result = highlightMatches('Hello World', 'World');
      expect(result).toContain('<mark');
      expect(result).toContain('World');
    });

    it('is case insensitive', () => {
      const result = highlightMatches('Hello World', 'world');
      expect(result).toContain('<mark');
    });

    it('returns original text if query is empty', () => {
      expect(highlightMatches('Hello World', '')).toBe('Hello World');
    });

    it('escapes special regex characters', () => {
      const result = highlightMatches('Price: $100', '$100');
      expect(result).toContain('<mark');
    });
  });

  describe('getSourceIcon', () => {
    it('returns correct icon for pdf', () => {
      expect(getSourceIcon('pdf')).toBe('📄');
    });

    it('returns correct icon for url', () => {
      expect(getSourceIcon('url')).toBe('🔗');
    });

    it('returns correct icon for email', () => {
      expect(getSourceIcon('email')).toBe('📧');
    });

    it('returns default icon for unknown type', () => {
      expect(getSourceIcon('unknown')).toBe('📄');
    });
  });

  describe('getStatusColor', () => {
    it('returns green for ready status', () => {
      const result = getStatusColor('ready');
      expect(result.bg).toContain('green');
      expect(result.text).toContain('green');
    });

    it('returns yellow for processing status', () => {
      const result = getStatusColor('processing');
      expect(result.bg).toContain('yellow');
    });

    it('returns red for failed status', () => {
      const result = getStatusColor('failed');
      expect(result.bg).toContain('red');
    });

    it('returns default for unknown status', () => {
      const result = getStatusColor('unknown');
      expect(result.bg).toContain('muted');
    });
  });

  describe('debounce', () => {
    beforeEach(() => {
      vi.useFakeTimers();
    });

    afterEach(() => {
      vi.useRealTimers();
    });

    it('delays function execution', () => {
      const fn = vi.fn();
      const debounced = debounce(fn, 100);

      debounced();
      expect(fn).not.toHaveBeenCalled();

      vi.advanceTimersByTime(100);
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('cancels previous calls', () => {
      const fn = vi.fn();
      const debounced = debounce(fn, 100);

      debounced();
      debounced();
      debounced();

      vi.advanceTimersByTime(100);
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('passes arguments correctly', () => {
      const fn = vi.fn();
      const debounced = debounce(fn, 100);

      debounced('arg1', 'arg2');
      vi.advanceTimersByTime(100);

      expect(fn).toHaveBeenCalledWith('arg1', 'arg2');
    });
  });

  describe('similarityToPercent', () => {
    it('converts similarity score to percentage', () => {
      expect(similarityToPercent(0.85)).toBe('85%');
    });

    it('rounds to nearest integer', () => {
      expect(similarityToPercent(0.856)).toBe('86%');
    });

    it('handles zero', () => {
      expect(similarityToPercent(0)).toBe('0%');
    });

    it('handles one', () => {
      expect(similarityToPercent(1)).toBe('100%');
    });
  });

  describe('getSimilarityLabel', () => {
    it('returns "Excellent match" for high scores', () => {
      expect(getSimilarityLabel(0.95)).toBe('Excellent match');
    });

    it('returns "Strong match" for good scores', () => {
      expect(getSimilarityLabel(0.85)).toBe('Strong match');
    });

    it('returns "Good match" for decent scores', () => {
      expect(getSimilarityLabel(0.75)).toBe('Good match');
    });

    it('returns "Partial match" for low scores', () => {
      expect(getSimilarityLabel(0.65)).toBe('Partial match');
    });
  });
});
