import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { DocumentCard } from './DocumentCard';
import type { Document } from '@/lib/api';

const baseDocument: Document = {
  id: 'doc-1',
  title: 'Quarterly Planning Notes',
  source_type: 'pdf',
  status: 'ready',
  created_at: '2026-03-01T10:00:00.000Z',
  word_count: 1200,
};

describe('DocumentCard', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders document title, source type, and status', () => {
    render(<DocumentCard document={baseDocument} />);

    expect(screen.getByText('Quarterly Planning Notes')).toBeInTheDocument();
    expect(screen.getByText('PDF')).toBeInTheDocument();
    expect(screen.getByText('Ready')).toBeInTheDocument();
  });

  it('calls onClick when the card is clicked', () => {
    const onClick = vi.fn();

    render(<DocumentCard document={baseDocument} onClick={onClick} />);

    fireEvent.click(screen.getByText('Quarterly Planning Notes'));

    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('exposes the actions menu button with an accessible label', () => {
    render(<DocumentCard document={baseDocument} />);

    expect(
      screen.getByRole('button', { name: /open document actions/i })
    ).toBeInTheDocument();
  });

  it('calls onDelete after the user confirms deletion', () => {
    const onDelete = vi.fn();
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    const { container } = render(<DocumentCard document={baseDocument} onDelete={onDelete} />);

    fireEvent.mouseEnter(container.firstChild as HTMLElement);
    fireEvent.click(screen.getByRole('button', { name: /open document actions/i }));
    fireEvent.click(screen.getByRole('button', { name: /delete/i }));

    expect(window.confirm).toHaveBeenCalledWith('Are you sure you want to delete this document?');
    expect(onDelete).toHaveBeenCalledTimes(1);
  });
});
