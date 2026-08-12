import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import {
  Skeleton,
  SkeletonText,
  SkeletonCard,
  SkeletonDocumentCard,
  SkeletonSearchResult,
  SkeletonTable,
  SkeletonAvatar,
  SkeletonButton,
  SkeletonGraph,
  SkeletonDashboard,
} from './Skeleton';

describe('Skeleton', () => {
  describe('Skeleton', () => {
    it('renders with default props', () => {
      const { container } = render(<Skeleton />);
      expect(container.firstChild).toBeInTheDocument();
    });

    it('applies text variant classes', () => {
      const { container } = render(<Skeleton variant="text" />);
      expect(container.firstChild).toHaveClass('rounded');
    });

    it('applies circular variant classes', () => {
      const { container } = render(<Skeleton variant="circular" />);
      expect(container.firstChild).toHaveClass('rounded-full');
    });

    it('applies rectangular variant classes', () => {
      const { container } = render(<Skeleton variant="rectangular" />);
      expect(container.firstChild).toHaveClass('rounded-lg');
    });

    it('applies pulse animation by default', () => {
      const { container } = render(<Skeleton />);
      expect(container.firstChild).toHaveClass('animate-pulse');
    });

    it('applies wave animation', () => {
      const { container } = render(<Skeleton animation="wave" />);
      expect(container.firstChild).toHaveClass('animate-shimmer');
    });

    it('applies no animation', () => {
      const { container } = render(<Skeleton animation="none" />);
      expect(container.firstChild).not.toHaveClass('animate-pulse');
      expect(container.firstChild).not.toHaveClass('animate-shimmer');
    });

    it('applies custom width as number', () => {
      const { container } = render(<Skeleton width={200} />);
      const element = container.firstChild as HTMLElement;
      expect(element.style.width).toBe('200px');
    });

    it('applies custom width as string', () => {
      const { container } = render(<Skeleton width="50%" />);
      const element = container.firstChild as HTMLElement;
      expect(element.style.width).toBe('50%');
    });

    it('applies custom height', () => {
      const { container } = render(<Skeleton height={100} />);
      const element = container.firstChild as HTMLElement;
      expect(element.style.height).toBe('100px');
    });

    it('applies custom className', () => {
      const { container } = render(<Skeleton className="custom-class" />);
      expect(container.firstChild).toHaveClass('custom-class');
    });

    it('has aria-hidden attribute', () => {
      const { container } = render(<Skeleton />);
      expect(container.firstChild).toHaveAttribute('aria-hidden', 'true');
    });
  });

  describe('SkeletonText', () => {
    it('renders default 3 lines', () => {
      const { container } = render(<SkeletonText />);
      const skeletons = container.querySelectorAll('[aria-hidden="true"]');
      expect(skeletons).toHaveLength(3);
    });

    it('renders custom number of lines', () => {
      const { container } = render(<SkeletonText lines={5} />);
      const skeletons = container.querySelectorAll('[aria-hidden="true"]');
      expect(skeletons).toHaveLength(5);
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonText className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonCard', () => {
    it('renders card skeleton', () => {
      const { container } = render(<SkeletonCard />);
      expect(container.firstChild).toHaveClass('bg-card');
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonCard className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonDocumentCard', () => {
    it('renders document card skeleton', () => {
      const { container } = render(<SkeletonDocumentCard />);
      expect(container.firstChild).toHaveClass('bg-card');
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonDocumentCard className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonSearchResult', () => {
    it('renders search result skeleton', () => {
      const { container } = render(<SkeletonSearchResult />);
      expect(container.firstChild).toHaveClass('bg-card');
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonSearchResult className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonTable', () => {
    it('renders table with default rows and columns', () => {
      const { container } = render(<SkeletonTable />);
      const rows = container.querySelectorAll('.flex.gap-4');
      expect(rows.length).toBeGreaterThan(0);
    });

    it('renders custom number of rows', () => {
      const { container } = render(<SkeletonTable rows={3} />);
      const rows = container.querySelectorAll('.flex.gap-4');
      expect(rows.length).toBeGreaterThanOrEqual(3);
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonTable className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonAvatar', () => {
    it('renders avatar with default size', () => {
      const { container } = render(<SkeletonAvatar />);
      const element = container.firstChild as HTMLElement;
      expect(element.style.width).toBe('40px');
      expect(element.style.height).toBe('40px');
    });

    it('renders avatar with custom size', () => {
      const { container } = render(<SkeletonAvatar size={60} />);
      const element = container.firstChild as HTMLElement;
      expect(element.style.width).toBe('60px');
      expect(element.style.height).toBe('60px');
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonAvatar className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonButton', () => {
    it('renders button skeleton', () => {
      const { container } = render(<SkeletonButton />);
      const element = container.firstChild as HTMLElement;
      expect(element.style.height).toBe('40px');
      expect(element.style.width).toBe('120px');
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonButton className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonGraph', () => {
    it('renders graph skeleton', () => {
      const { container } = render(<SkeletonGraph />);
      expect(container.firstChild).toHaveClass('bg-card');
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonGraph className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });

  describe('SkeletonDashboard', () => {
    it('renders dashboard skeleton', () => {
      const { container } = render(<SkeletonDashboard />);
      expect(container.firstChild).toBeInTheDocument();
    });

    it('renders stats grid', () => {
      const { container } = render(<SkeletonDashboard />);
      const grid = container.querySelector('.grid.grid-cols-2');
      expect(grid).toBeInTheDocument();
    });

    it('applies custom className', () => {
      const { container } = render(<SkeletonDashboard className="custom" />);
      expect(container.firstChild).toHaveClass('custom');
    });
  });
});
