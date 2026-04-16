import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { SemanticSearchBar } from './SemanticSearchBar';
import * as api from '@/lib/api';
import * as store from '@/lib/store';

// Mock the API
vi.mock('@/lib/api', () => ({
  searchVault: vi.fn(),
}));

// Mock the store
vi.mock('@/lib/store', () => ({
  useAppStore: vi.fn(),
}));

describe('SemanticSearchBar', () => {
  const mockSetSearchResults = vi.fn();
  const mockOnResultsChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    // Mock store
    (store.useAppStore as any).mockImplementation((fn: any) => {
      if (fn.toString().includes('setSearchResults')) {
        return mockSetSearchResults;
      }
      return null;
    });
  });

  it('renders search input with placeholder', () => {
    render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    expect(input).toBeInTheDocument();
  });

  it('renders a named search form', () => {
    render(<SemanticSearchBar vaultId="test-vault" />);

    expect(screen.getByRole('textbox')).toBeInTheDocument();
    expect(screen.getByRole('form', { name: /semantic search/i })).toBeInTheDocument();
  });

  it('displays loading spinner when searching', async () => {
    const searchPromise = new Promise<api.SearchResult[]>((resolve) => {
      setTimeout(() => resolve([]), 100);
    });
    (api.searchVault as any).mockImplementation(() => searchPromise);

    const { container } = render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    fireEvent.change(input, { target: { value: 'test query' } });
    fireEvent.submit(input.closest('form')!);

    await waitFor(() => {
      const submitButton = container.querySelector('button[type="submit"]') as HTMLButtonElement;
      expect(submitButton).toBeDisabled();
      expect(document.querySelector('.animate-spin')).toBeInTheDocument();
    });
  });

  it('displays search results when query returns results', async () => {
    const mockResults = [
      {
        chunk_id: 'chunk-1',
        document_id: 'doc-1',
        document_title: 'Test Document',
        content: 'Test content...',
        source_type: 'pdf',
        similarity: 0.85,
      },
    ];

    (api.searchVault as any).mockResolvedValue(mockResults);

    render(
      <SemanticSearchBar vaultId="test-vault" onResultsChange={mockOnResultsChange} />
    );

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    fireEvent.change(input, { target: { value: 'test query' } });
    fireEvent.submit(input.closest('form')!);

    // Wait for results
    await waitFor(() => {
      expect(screen.getByText('Test Document')).toBeInTheDocument();
    });

    expect(mockOnResultsChange).toHaveBeenCalledWith(mockResults);
  });

  it('shows result count', async () => {
    const mockResults = [
      {
        chunk_id: 'chunk-1',
        document_id: 'doc-1',
        document_title: 'Test',
        content: 'Test',
        source_type: 'pdf',
        similarity: 0.85,
      },
    ];

    (api.searchVault as any).mockResolvedValue(mockResults);

    render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    fireEvent.change(input, { target: { value: 'test' } });
    fireEvent.submit(input.closest('form')!);

    await waitFor(() => {
      expect(
        screen.getByText(
          (_, element) => element?.tagName === 'SPAN' && element.textContent === 'Found 1 results'
        )
      ).toBeInTheDocument();
    });
  });

  it('shows similarity percentage', async () => {
    const mockResults = [
      {
        chunk_id: 'chunk-1',
        document_id: 'doc-1',
        document_title: 'Test',
        content: 'Test',
        source_type: 'pdf',
        similarity: 0.85,
      },
    ];

    (api.searchVault as any).mockResolvedValue(mockResults);

    render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    fireEvent.change(input, { target: { value: 'test' } });
    fireEvent.submit(input.closest('form')!);

    await waitFor(() => {
      expect(screen.getByText(/85% match/i)).toBeInTheDocument();
    });
  });

  it('clears search when clear button clicked', async () => {
    render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);

    fireEvent.change(input, { target: { value: 'test' } });
    expect(input).toHaveValue('test');

    const clearButton = screen.getByRole('button', { name: /clear search query/i });
    fireEvent.click(clearButton);

    expect(input).toHaveValue('');
  });

  it('does not search with empty query', async () => {
    render(<SemanticSearchBar vaultId="test-vault" />);

    const form = screen.getByRole('form', { name: /semantic search/i });
    fireEvent.submit(form);

    expect(api.searchVault).not.toHaveBeenCalled();
  });

  it('handles search error gracefully', async () => {
    (api.searchVault as any).mockRejectedValue(new Error('Search failed'));
    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    fireEvent.change(input, { target: { value: 'test' } });

    await expect(async () => {
      fireEvent.submit(input.closest('form')!);
      await waitFor(() => {
        expect(consoleErrorSpy).toHaveBeenCalledWith('Search failed:', expect.any(Error));
      });
    }).not.toThrow();
  });

  it('displays source type badge', async () => {
    const mockResults = [
      {
        chunk_id: 'chunk-1',
        document_id: 'doc-1',
        document_title: 'Test',
        content: 'Test',
        source_type: 'note',
        similarity: 0.85,
      },
    ];

    (api.searchVault as any).mockResolvedValue(mockResults);

    render(<SemanticSearchBar vaultId="test-vault" />);

    const input = screen.getByPlaceholderText(/search your knowledge vault/i);
    fireEvent.change(input, { target: { value: 'test' } });
    fireEvent.submit(input.closest('form')!);

    await waitFor(() => {
      expect(screen.getByText('note')).toBeInTheDocument();
    });
  });
});
