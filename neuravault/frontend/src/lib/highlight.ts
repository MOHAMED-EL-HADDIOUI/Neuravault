/**
 * Utility function to highlight search terms in text.
 *
 * @param text - The text to highlight
 * @param query - The search query
 * @returns Text segments with highlight metadata
 */
export interface HighlightSegment {
  text: string;
  isMatch: boolean;
}

export function highlightSearchTerms(text: string, query: string): HighlightSegment[] {
  if (!text) return [];
  if (!query) return [{ text, isMatch: false }];

  // Split query into individual terms
  const terms = query
    .toLowerCase()
    .split(/\s+/)
    .filter(term => term.length > 2); // Only highlight terms > 2 chars

  if (terms.length === 0) return [{ text, isMatch: false }];

  // Locate all literal occurrences of every term (no dynamic RegExp)
  const lowerText = text.toLowerCase();
  const occurrences: Array<{ start: number; end: number }> = [];

  for (const term of terms) {
    let index = lowerText.indexOf(term);
    while (index !== -1) {
      occurrences.push({ start: index, end: index + term.length });
      index = lowerText.indexOf(term, index + term.length);
    }
  }

  // Sort and merge overlapping occurrences
  occurrences.sort((a, b) => a.start - b.start || b.end - a.end);
  const merged: Array<{ start: number; end: number }> = [];
  for (const occurrence of occurrences) {
    const last = merged[merged.length - 1];
    if (last && occurrence.start <= last.end) {
      last.end = Math.max(last.end, occurrence.end);
    } else {
      merged.push({ start: occurrence.start, end: occurrence.end });
    }
  }

  if (merged.length === 0) return [{ text, isMatch: false }];

  const segments: HighlightSegment[] = [];
  let lastIndex = 0;

  for (const { start, end } of merged) {
    if (start > lastIndex) {
      segments.push({
        text: text.slice(lastIndex, start),
        isMatch: false,
      });
    }

    segments.push({
      text: text.slice(start, end),
      isMatch: true,
    });

    lastIndex = end;
  }

  if (lastIndex < text.length) {
    segments.push({
      text: text.slice(lastIndex),
      isMatch: false,
    });
  }

  return segments.length > 0 ? segments : [{ text, isMatch: false }];
}

/**
 * Extract snippet around search terms.
 *
 * @param text - Full text
 * @param query - Search query
 * @param contextLength - Characters of context around match
 * @returns Snippet with highlighted terms
 */
export function extractSnippet(
  text: string,
  query: string,
  contextLength: number = 150
): string {
  if (!query || !text) return text.slice(0, contextLength * 2) + '...';

  const terms = query.toLowerCase().split(/\s+/).filter(t => t.length > 2);
  if (terms.length === 0) return text.slice(0, contextLength * 2) + '...';

  // Find first occurrence of any term
  const lowerText = text.toLowerCase();
  let firstIndex = -1;

  for (const term of terms) {
    const index = lowerText.indexOf(term);
    if (index !== -1 && (firstIndex === -1 || index < firstIndex)) {
      firstIndex = index;
    }
  }

  if (firstIndex === -1) {
    return text.slice(0, contextLength * 2) + '...';
  }

  // Extract snippet around the match
  const start = Math.max(0, firstIndex - contextLength);
  const end = Math.min(text.length, firstIndex + contextLength);

  let snippet = text.slice(start, end);

  // Add ellipsis
  if (start > 0) snippet = '...' + snippet;
  if (end < text.length) snippet = snippet + '...';

  return snippet;
}
