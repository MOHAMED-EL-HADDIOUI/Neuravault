import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import PageLayout from './PageLayout';

describe('PageLayout', () => {
  it('renders children content', () => {
    render(
      <PageLayout>
        <div>Test Content</div>
      </PageLayout>
    );

    expect(screen.getByText('Test Content')).toBeInTheDocument();
  });

  it('renders skip navigation link', () => {
    render(<PageLayout><div>Content</div></PageLayout>);

    const skipLink = screen.getByText(/skip to main content/i);
    expect(skipLink).toBeInTheDocument();
    expect(skipLink).toHaveAttribute('href', '#main-content');
  });

  it('has proper ARIA landmarks', () => {
    render(<PageLayout><div>Content</div></PageLayout>);

    expect(screen.getByRole('banner')).toBeInTheDocument(); // header
    expect(screen.getByRole('navigation')).toBeInTheDocument(); // nav
    expect(screen.getByRole('main')).toBeInTheDocument(); // main content
  });

  it('main content has correct id for skip navigation', () => {
    render(<PageLayout><div>Content</div></PageLayout>);

    const main = screen.getByRole('main');
    expect(main).toHaveAttribute('id', 'main-content');
  });

  it('renders header with app name', () => {
    render(<PageLayout><div>Content</div></PageLayout>);

    expect(screen.getByText(/neuravault/i)).toBeInTheDocument();
  });

  it('renders navigation menu', () => {
    render(<PageLayout><div>Content</div></PageLayout>);

    const nav = screen.getByRole('navigation');
    expect(nav).toBeInTheDocument();
  });

  it('applies correct CSS classes for layout', () => {
    const { container } = render(<PageLayout><div>Content</div></PageLayout>);

    const main = container.querySelector('main');
    expect(main).toHaveClass('flex-1');
  });
});
