'use client';

/**
 * Skip Navigation Link Component
 *
 * Provides keyboard users with a way to skip repetitive navigation
 * and jump directly to main content. This is a WCAG 2.1 Level A requirement.
 *
 * The link is visually hidden but becomes visible when focused via keyboard.
 */
export function SkipNavigation() {
  return (
    <a
      href="#main-content"
      className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-primary focus:text-primary-foreground focus:rounded-lg focus:shadow-lg focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2"
    >
      Skip to main content
    </a>
  );
}
