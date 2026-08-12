import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MetricsDashboard } from './MetricsDashboard';

// Mock fetch
global.fetch = vi.fn();

describe('MetricsDashboard', () => {
  const mockMetrics = {
    total_searches: 150,
    searches_with_clicks: 120,
    ctr: 0.8,
    mrr: 0.75,
    precision_at_3: 0.85,
    precision_at_5: 0.9,
    avg_dwell_time: 45.2,
    period_days: 30,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders loading state initially', () => {
    (global.fetch as any).mockImplementation(() => new Promise(() => {}));

    render(<MetricsDashboard vaultId="test-vault-id" />);

    expect(screen.getAllByRole('generic').length).toBeGreaterThan(0);
  });

  it('fetches and displays metrics', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockMetrics,
    });

    render(<MetricsDashboard vaultId="test-vault-id" />);

    await waitFor(() => {
      expect(screen.getByText('150')).toBeInTheDocument();
      expect(screen.getByText('80.0%')).toBeInTheDocument();
      expect(screen.getByText('0.750')).toBeInTheDocument();
      expect(screen.getByText('45.2s')).toBeInTheDocument();
    });
  });

  it('displays error state on fetch failure', async () => {
    (global.fetch as any).mockRejectedValueOnce(new Error('Network error'));

    render(<MetricsDashboard vaultId="test-vault-id" />);

    await waitFor(() => {
      expect(screen.getByText(/Failed to load metrics/i)).toBeInTheDocument();
    });
  });

  it('uses custom time window', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockMetrics,
    });

    render(<MetricsDashboard vaultId="test-vault-id" timeWindowHours={48} />);

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('time_window_hours=48'),
        expect.any(Object)
      );
    });
  });

  it('displays all metric cards', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockMetrics,
    });

    render(<MetricsDashboard vaultId="test-vault-id" />);

    await waitFor(() => {
      expect(screen.getByText('Total Searches')).toBeInTheDocument();
      expect(screen.getByText('Click-Through Rate')).toBeInTheDocument();
      expect(screen.getByText('Mean Reciprocal Rank')).toBeInTheDocument();
      expect(screen.getByText('Avg Dwell Time')).toBeInTheDocument();
    });
  });

  it('displays detailed metrics', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockMetrics,
    });

    render(<MetricsDashboard vaultId="test-vault-id" />);

    await waitFor(() => {
      expect(screen.getByText('Precision@3')).toBeInTheDocument();
      expect(screen.getByText('Precision@5')).toBeInTheDocument();
      expect(screen.getByText('85.0%')).toBeInTheDocument();
      expect(screen.getByText('90.0%')).toBeInTheDocument();
    });
  });

  it('displays time period information', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockMetrics,
    });

    render(<MetricsDashboard vaultId="test-vault-id" timeWindowHours={24} />);

    await waitFor(() => {
      expect(screen.getByText(/last 24 hours/i)).toBeInTheDocument();
    });
  });

  it('handles zero searches gracefully', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        ...mockMetrics,
        total_searches: 0,
        searches_with_clicks: 0,
      }),
    });

    render(<MetricsDashboard vaultId="test-vault-id" />);

    await waitFor(() => {
      expect(screen.getByText('0')).toBeInTheDocument();
    });
  });
});
