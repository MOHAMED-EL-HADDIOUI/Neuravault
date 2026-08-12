import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import OnboardingFlow from './OnboardingFlow';

const mockPush = vi.fn();

vi.mock('next/navigation', () => ({
  useRouter: vi.fn(() => ({
    push: mockPush,
  })),
}));

vi.mock('@/lib/api', () => ({
  createVault: vi.fn(),
  uploadDocument: vi.fn(),
}));

describe('OnboardingFlow', () => {
  it('renders first step of onboarding', () => {
    render(<OnboardingFlow />);

    expect(screen.getByText(/welcome/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /next|continue/i })).toBeInTheDocument();
  });

  it('progresses through steps', async () => {
    render(<OnboardingFlow />);

    const nextButton = screen.getByRole('button', { name: /next|continue/i });

    // Step 1
    expect(screen.getByText(/welcome/i)).toBeInTheDocument();
    fireEvent.click(nextButton);

    // Step 2
    await waitFor(() => {
      expect(screen.getByText(/create.*vault|vault.*name/i)).toBeInTheDocument();
    });

    fireEvent.click(nextButton);

    // Step 3
    await waitFor(() => {
      expect(screen.getByText(/upload|document/i)).toBeInTheDocument();
    });
  });

  it('allows skipping onboarding', () => {
    render(<OnboardingFlow />);

    const skipButton = screen.getByRole('button', { name: /skip/i });
    expect(skipButton).toBeInTheDocument();

    fireEvent.click(skipButton);
  });

  it('shows progress indicator', () => {
    render(<OnboardingFlow />);

    // Should show step indicators (e.g., "1 of 3")
    expect(screen.getByText(/1.*3|step 1/i)).toBeInTheDocument();
  });

  it('disables next button until required fields are filled', async () => {
    render(<OnboardingFlow />);

    // Go to vault creation step
    const nextButton = screen.getByRole('button', { name: /next|continue/i });
    fireEvent.click(nextButton);

    await waitFor(() => {
      const input = screen.getByLabelText(/vault name/i);
      expect(input).toBeInTheDocument();
    });

    // Next button should be disabled without input
    expect(nextButton).toBeDisabled();

    // Fill input
    const input = screen.getByLabelText(/vault name/i);
    fireEvent.change(input, { target: { value: 'My First Vault' } });

    // Next button should be enabled
    await waitFor(() => {
      expect(nextButton).not.toBeDisabled();
    });
  });

  it('allows going back to previous step', async () => {
    render(<OnboardingFlow />);

    const nextButton = screen.getByRole('button', { name: /next|continue/i });
    fireEvent.click(nextButton);

    await waitFor(() => {
      const backButton = screen.getByRole('button', { name: /back|previous/i });
      expect(backButton).toBeInTheDocument();

      fireEvent.click(backButton);
    });

    // Should be back at step 1
    expect(screen.getByText(/welcome/i)).toBeInTheDocument();
  });

  it('completes onboarding and redirects', async () => {
    const { useRouter } = await import('next/navigation');
    const mockPush = vi.fn();
    (useRouter as any).mockReturnValue({ push: mockPush });

    render(<OnboardingFlow />);

    // Complete all steps
    const nextButton = screen.getByRole('button', { name: /next|continue/i });

    fireEvent.click(nextButton); // Step 2
    await waitFor(() => screen.getByLabelText(/vault name/i));

    fireEvent.change(screen.getByLabelText(/vault name/i), {
      target: { value: 'Test Vault' }
    });

    fireEvent.click(nextButton); // Step 3
    await waitFor(() => screen.getByText(/upload|document/i));

    const finishButton = screen.getByRole('button', { name: /finish|complete/i });
    fireEvent.click(finishButton);

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/dashboard');
    });
  });
});
