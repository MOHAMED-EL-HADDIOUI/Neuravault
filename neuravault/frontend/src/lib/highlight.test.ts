import { describe, it, expect } from 'vitest';
import { highlightSearchTerms, extractSnippet } from './highlight';

describe('highlight', () => {
  describe('highlightSearchTerms', () => {
    it('highlights single term', () => {
      const result = highlightSearchTerms('Hello World', 'World');
      expect(result.some((segment) => segment.isMatch)).toBe(true);
      expect(result.map((segment) => segment.text).join('')).toBe('Hello World');
    });

    it('highlights multiple terms', () => {
      const result = highlightSearchTerms('Hello World', 'Hello World');
      expect(result.filter((segment) => segment.isMatch).length).toBeGreaterThan(0);
    });

    it('is case insensitive', () => {
      const result = highlightSearchTerms('Hello World', 'world');
      expect(result.find((segment) => segment.isMatch)?.text).toBe('World');
    });

    it('ignores short terms (2 chars or less)', () => {
      const result = highlightSearchTerms('Hello World', 'to');
      expect(result).toEqual([{ text: 'Hello World', isMatch: false }]);
    });

    it('escapes special regex characters', () => {
      const result = highlightSearchTerms('Price: $100', '$100');
      expect(result.some((segment) => segment.isMatch)).toBe(true);
    });

    it('returns original text if query is empty', () => {
      expect(highlightSearchTerms('Hello World', '')).toEqual([{ text: 'Hello World', isMatch: false }]);
    });

    it('returns original text if text is empty', () => {
      expect(highlightSearchTerms('', 'query')).toEqual([]);
    });

    it('handles multiple occurrences', () => {
      const result = highlightSearchTerms('test test test', 'test');
      const matches = result.filter((segment) => segment.isMatch);
      expect(matches.length).toBe(3);
    });
  });

  describe('extractSnippet', () => {
    const longText = 'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.';

    it('extracts snippet around first match', () => {
      const result = extractSnippet(longText, 'tempor');
      expect(result).toContain('tempor');
      expect(result.length).toBeLessThan(longText.length);
    });

    it('adds leading ellipsis if match is not at start', () => {
      const result = extractSnippet(longText, 'veniam', 50);
      expect(result).toMatch(/^\.\.\./);
    });

    it('adds trailing ellipsis if match is not at end', () => {
      const result = extractSnippet(longText, 'Lorem');
      expect(result).toMatch(/\.\.\.$/);
    });

    it('respects context length', () => {
      const result = extractSnippet(longText, 'tempor', 50);
      expect(result.length).toBeLessThanOrEqual(150); // 50 before + 50 after + ellipsis
    });

    it('returns truncated text if no match found', () => {
      const result = extractSnippet(longText, 'nonexistent');
      expect(result).toContain('Lorem');
      expect(result).toMatch(/\.\.\.$/);
    });

    it('handles empty query', () => {
      const result = extractSnippet(longText, '');
      expect(result).toContain('Lorem');
      expect(result).toMatch(/\.\.\.$/);
    });

    it('handles empty text', () => {
      const result = extractSnippet('', 'query');
      expect(result).toBe('...');
    });

    it('ignores short terms (2 chars or less)', () => {
      const result = extractSnippet(longText, 'to');
      expect(result).toContain('Lorem');
    });

    it('finds first occurrence when multiple terms match', () => {
      const result = extractSnippet(longText, 'Lorem dolor');
      expect(result).toContain('Lorem');
    });

    it('handles match at start of text', () => {
      const result = extractSnippet('Start of text with more content', 'Start', 20);
      expect(result).not.toMatch(/^\.\.\./);
      expect(result).toMatch(/\.\.\.$/);
    });

    it('handles match at end of text', () => {
      const text = 'This is a long text with some content at the very end';
      const result = extractSnippet(text, 'end', 10);
      expect(result).toMatch(/^\.\.\./);
      expect(result).not.toMatch(/\.\.\.$/);
    });
  });
});
