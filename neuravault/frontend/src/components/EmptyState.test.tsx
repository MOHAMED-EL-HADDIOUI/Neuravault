import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { EmptyState } from './EmptyState';
import { FileText } from 'lucide-react';

describe('EmptyState', () => {
  it('renders with required props', () => {
    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started by uploading your first document"
      />
    );

    expect(screen.getByText('No documents')).toBeInTheDocument();
    expect(screen.getByText('Get started by uploading your first document')).toBeInTheDocument();
  });

  it('renders icon', () => {
    const { container } = render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started by uploading your first document"
      />
    );

    const icon = container.querySelector('svg');
    expect(icon).toBeInTheDocument();
  });

  it('renders primary action button', () => {
    const handleClick = vi.fn();

    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started by uploading your first document"
        action={{ label: 'Upload Document', onClick: handleClick }}
      />
    );

    const button = screen.getByRole('button', { name: /upload document/i });
    expect(button).toBeInTheDocument();

    fireEvent.click(button);
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('renders secondary action button', () => {
    const handleClick = vi.fn();

    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started by uploading your first document"
        secondaryAction={{ label: 'Learn More', onClick: handleClick }}
      />
    );

    const button = screen.getByRole('button', { name: /learn more/i });
    expect(button).toBeInTheDocument();

    fireEvent.click(button);
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('renders both action buttons', () => {
    const handlePrimary = vi.fn();
    const handleSecondary = vi.fn();

    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started by uploading your first document"
        action={{ label: 'Upload', onClick: handlePrimary }}
        secondaryAction={{ label: 'Learn More', onClick: handleSecondary }}
      />
    );

    expect(screen.getByRole('button', { name: /upload/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /learn more/i })).toBeInTheDocument();
  });

  it('does not render action buttons when not provided', () => {
    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started by uploading your first document"
      />
    );

    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });

  it('applies correct styling to primary action', () => {
    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started"
        action={{ label: 'Upload', onClick: vi.fn() }}
      />
    );

    const button = screen.getByRole('button', { name: /upload/i });
    expect(button).toHaveClass('bg-primary');
    expect(button).toHaveClass('text-primary-foreground');
  });

  it('applies correct styling to secondary action', () => {
    render(
      <EmptyState
        icon={FileText}
        title="No documents"
        description="Get started"
        secondaryAction={{ label: 'Learn', onClick: vi.fn() }}
      />
    );

    const button = screen.getByRole('button', { name: /learn/i });
    expect(button).toHaveClass('bg-muted');
  });
});
