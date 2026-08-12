import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SkipNavigation } from './SkipNavigation';

describe('SkipNavigation', () => {
  it('renders skip navigation link', () => {
    render(<SkipNavigation />);

    const link = screen.getByText(/skip to main content/i);
    expect(link).toBeInTheDocument();
  });

  it('has correct href attribute', () => {
    render(<SkipNavigation />);

    const link = screen.getByText(/skip to main content/i);
    expect(link).toHaveAttribute('href', '#main-content');
  });

  it('is an anchor element', () => {
    render(<SkipNavigation />);

    const link = screen.getByText(/skip to main content/i);
    expect(link.tagName).toBe('A');
  });

  it('has sr-only class for screen readers', () => {
    render(<SkipNavigation />);

    const link = screen.getByText(/skip to main content/i);
    expect(link).toHaveClass('sr-only');
  });

  it('has focus styles', () => {
    render(<SkipNavigation />);

    const link = screen.getByText(/skip to main content/i);
    expect(link).toHaveClass('focus:not-sr-only');
    expect(link).toHaveClass('focus:absolute');
  });

  it('has accessibility styling on focus', () => {
    render(<SkipNavigation />);

    const link = screen.getByText(/skip to main content/i);
    expect(link).toHaveClass('focus:bg-primary');
    expect(link).toHaveClass('focus:text-primary-foreground');
    expect(link).toHaveClass('focus:ring-2');
  });
});
