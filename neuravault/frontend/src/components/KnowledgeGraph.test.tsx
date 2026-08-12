import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { KnowledgeGraph } from './KnowledgeGraph';

vi.mock('@/lib/api', () => ({
  getKnowledgeGraph: vi.fn(),
}));

describe('KnowledgeGraph', () => {
  const mockVaultId = 'test-vault-id';
  const mockGraphData = {
    nodes: [
      { id: '1', title: 'Document 1', source_type: 'note' },
      { id: '2', title: 'Document 2', source_type: 'pdf' },
    ],
    links: [
      { source: '1', target: '2', value: 0.8 },
    ],
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders loading state initially', () => {
    const { getKnowledgeGraph } = require('@/lib/api');
    getKnowledgeGraph.mockImplementation(() => new Promise(() => {}));

    render(<KnowledgeGraph vaultId={mockVaultId} />);

    expect(screen.getByText(/loading/i)).toBeInTheDocument();
  });

  it('renders graph after data loads', async () => {
    const { getKnowledgeGraph } = require('@/lib/api');
    getKnowledgeGraph.mockResolvedValue(mockGraphData);

    render(<KnowledgeGraph vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument();
    });

    // Check if SVG canvas is rendered
    const svg = document.querySelector('svg');
    expect(svg).toBeInTheDocument();
  });

  it('displays error message on API failure', async () => {
    const { getKnowledgeGraph } = require('@/lib/api');
    getKnowledgeGraph.mockRejectedValue(new Error('Failed to load'));

    render(<KnowledgeGraph vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.getByText(/error|failed/i)).toBeInTheDocument();
    });
  });

  it('shows empty state when no nodes', async () => {
    const { getKnowledgeGraph } = require('@/lib/api');
    getKnowledgeGraph.mockResolvedValue({ nodes: [], links: [] });

    render(<KnowledgeGraph vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.getByText(/no connections|empty/i)).toBeInTheDocument();
    });
  });

  it('renders graph metadata after data loads', async () => {
    const { getKnowledgeGraph } = require('@/lib/api');
    getKnowledgeGraph.mockResolvedValue(mockGraphData);

    render(<KnowledgeGraph vaultId={mockVaultId} />);

    await waitFor(() => {
      const svg = document.querySelector('svg');
      expect(svg).toBeInTheDocument();
    });

    expect(screen.getByText(/Nodes:/i)).toBeInTheDocument();
    expect(screen.getByText(/Connections:/i)).toBeInTheDocument();
  });

  it('renders tooltip content as text instead of raw html', async () => {
    const { getKnowledgeGraph } = require('@/lib/api');
    getKnowledgeGraph.mockResolvedValue({
      nodes: [
        {
          id: '1',
          title: '<img src=x onerror=alert(1)>Malicious',
          source_type: 'note',
        },
      ],
      links: [],
    });

    render(<KnowledgeGraph vaultId={mockVaultId} />);

    await waitFor(() => {
      const nodes = document.querySelectorAll('circle');
      expect(nodes.length).toBe(1);
    });

    const node = document.querySelector('circle');
    expect(node).toBeInTheDocument();

    fireEvent.mouseOver(node as Element);

    const tooltip = document.querySelector('.graph-tooltip');
    expect(tooltip).toBeInTheDocument();
    expect(tooltip?.innerHTML).not.toContain('<img');
    expect(tooltip?.innerHTML).toContain('&lt;img');
    expect(tooltip?.textContent).toContain('<img src=x onerror=alert(1)>Malicious');
  });
});
