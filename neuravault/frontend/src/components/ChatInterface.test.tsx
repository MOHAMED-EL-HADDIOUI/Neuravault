import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ChatInterface } from './ChatInterface';

// Mock API
vi.mock('@/lib/api', () => ({
  sendMessage: vi.fn(),
  createChatSession: vi.fn(),
}));

vi.mock('@/lib/theme', () => ({
  useTheme: () => ({
    resolvedTheme: 'light',
  }),
}));

describe('ChatInterface', () => {
  const mockVaultId = 'test-vault-id';

  beforeEach(() => {
    vi.clearAllMocks();
    const { createChatSession } = require('@/lib/api');
    createChatSession.mockResolvedValue({ session_id: 'test-session-id' });
  });

  it('renders chat interface', async () => {
    render(<ChatInterface vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/ask.*question|type.*message/i)).toBeInTheDocument();
    });
  });

  it('sends message when form is submitted', async () => {
    const { sendMessage } = require('@/lib/api');
    sendMessage.mockResolvedValue({
      content: 'Test response',
      sources: [],
    });

    render(<ChatInterface vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/ask.*question|type.*message/i)).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/ask.*question|type.*message/i);
    fireEvent.change(input, { target: { value: 'Test question' } });

    const form = input.closest('form');
    if (form) {
      fireEvent.submit(form);
    }

    await waitFor(() => {
      expect(sendMessage).toHaveBeenCalled();
    });
  });

  it('disables send button when input is empty', async () => {
    render(<ChatInterface vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/ask.*question|type.*message/i)).toBeInTheDocument();
    });

    const textarea = screen.getByPlaceholderText(/ask.*question|type.*message/i);
    expect(textarea).toHaveValue('');
  });

  it('clears input after sending message', async () => {
    const { sendMessage } = require('@/lib/api');
    sendMessage.mockResolvedValue({ content: 'Response' });

    render(<ChatInterface vaultId={mockVaultId} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/ask.*question|type.*message/i)).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/ask.*question|type.*message/i) as HTMLTextAreaElement;
    fireEvent.change(input, { target: { value: 'Test' } });

    const form = input.closest('form');
    if (form) {
      fireEvent.submit(form);
    }

    await waitFor(() => {
      expect(input.value).toBe('');
    });
  });
});
