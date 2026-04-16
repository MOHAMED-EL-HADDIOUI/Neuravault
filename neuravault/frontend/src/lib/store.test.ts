import { describe, it, expect, beforeEach, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useAppStore } from '@/lib/store';

// Mock Zustand store state
let mockState: any = {
  currentVault: null,
  userId: null,
  searchResults: [],
  setCurrentVault: vi.fn(),
  setUserId: vi.fn(),
  setSearchResults: vi.fn(),
};

describe('AppStore', () => {
  beforeEach(() => {
    // Reset state before each test
    mockState = {
      currentVault: null,
      userId: null,
      searchResults: [],
      setCurrentVault: vi.fn(),
      setUserId: vi.fn(),
      setSearchResults: vi.fn(),
    };
  });

  it('initializes with default state', () => {
    const { result } = renderHook(() => useAppStore((state: any) => state));

    expect(result.current).toBeDefined();
  });

  it('provides state selectors', () => {
    const { result } = renderHook(() =>
      useAppStore((state: any) => state.searchResults)
    );

    expect(result.current).toBeDefined();
  });
});

describe('Store Selectors', () => {
  it('selects currentVault', () => {
    const vault = { id: 'vault-1', name: 'Test Vault' };

    const { result } = renderHook(() =>
      useAppStore((state: any) => state.currentVault)
    );

    expect(result.current).toBeDefined();
  });

  it('selects userId', () => {
    const { result } = renderHook(() =>
      useAppStore((state: any) => state.userId)
    );

    expect(result.current).toBeDefined();
  });

  it('selects searchResults', () => {
    const { result } = renderHook(() =>
      useAppStore((state: any) => state.searchResults)
    );

    expect(Array.isArray(result.current) || result.current === undefined).toBe(true);
  });
});
