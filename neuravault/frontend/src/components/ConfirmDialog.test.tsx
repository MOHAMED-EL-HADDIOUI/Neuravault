import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ConfirmDialog, useConfirmDialog } from './ConfirmDialog';

describe('ConfirmDialog', () => {
  it('does not render when not open', () => {
    const { container } = render(
      <ConfirmDialog
        isOpen={false}
        title="Confirm"
        message="Are you sure?"
        onConfirm={() => {}}
        onCancel={() => {}}
      />
    );

    expect(container.firstChild).toBeNull();
  });

  it('renders when open', () => {
    render(
      <ConfirmDialog
        isOpen={true}
        title="Delete Item"
        message="Are you sure you want to delete this?"
        onConfirm={() => {}}
        onCancel={() => {}}
      />
    );

    expect(screen.getByText('Delete Item')).toBeInTheDocument();
    expect(screen.getByText(/are you sure/i)).toBeInTheDocument();
  });

  it('calls onConfirm when confirm button is clicked', () => {
    const onConfirm = vi.fn();

    render(
      <ConfirmDialog
        isOpen={true}
        title="Confirm"
        message="Proceed?"
        onConfirm={onConfirm}
        onCancel={() => {}}
        confirmText="Yes"
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /yes/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it('calls onCancel when cancel button is clicked', () => {
    const onCancel = vi.fn();

    render(
      <ConfirmDialog
        isOpen={true}
        title="Confirm"
        message="Proceed?"
        onConfirm={() => {}}
        onCancel={onCancel}
        cancelText="No"
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /no/i }));
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it('applies danger variant styling', () => {
    render(
      <ConfirmDialog
        isOpen={true}
        title="Delete"
        message="This is permanent"
        onConfirm={() => {}}
        onCancel={() => {}}
        variant="danger"
      />
    );

    const confirmButton = screen.getByRole('button', { name: /confirm|delete/i });
    expect(confirmButton).toHaveClass(/danger|destructive|red/);
  });

  it('closes on escape key', () => {
    const onCancel = vi.fn();

    render(
      <ConfirmDialog
        isOpen={true}
        title="Confirm"
        message="Proceed?"
        onConfirm={() => {}}
        onCancel={onCancel}
      />
    );

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(onCancel).toHaveBeenCalled();
  });
});

describe('useConfirmDialog hook', () => {
  const TestComponent = () => {
    const { showConfirm, ConfirmDialog } = useConfirmDialog();

    const handleDelete = async () => {
      const confirmed = await showConfirm({
        title: 'Delete Item',
        message: 'Are you sure?',
        variant: 'danger',
      });

      if (confirmed) {
        // Perform delete
      }
    };

    return (
      <>
        <button onClick={handleDelete}>Delete</button>
        <ConfirmDialog />
      </>
    );
  };

  it('shows dialog when showConfirm is called', async () => {
    render(<TestComponent />);

    fireEvent.click(screen.getByRole('button', { name: /delete/i }));

    expect(await screen.findByText('Delete Item')).toBeInTheDocument();
  });

  it('resolves promise with true on confirm', async () => {
    const TestComponentWithCallback = () => {
      const { showConfirm, ConfirmDialog } = useConfirmDialog();
      const [result, setResult] = React.useState<boolean | null>(null);

      const handleClick = async () => {
        const confirmed = await showConfirm({
          title: 'Confirm',
          message: 'Proceed?',
        });
        setResult(confirmed);
      };

      return (
        <>
          <button onClick={handleClick}>Test</button>
          {result !== null && <div>Result: {result.toString()}</div>}
          <ConfirmDialog />
        </>
      );
    };

    render(<TestComponentWithCallback />);

    fireEvent.click(screen.getByRole('button', { name: /test/i }));

    const confirmButton = await screen.findByRole('button', { name: /confirm/i });
    fireEvent.click(confirmButton);

    expect(await screen.findByText('Result: true')).toBeInTheDocument();
  });
});
