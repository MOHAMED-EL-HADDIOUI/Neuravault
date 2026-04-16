import { create } from 'zustand';
import { Document, Vault, SearchResult } from './api';

interface AppState {
  // Current vault
  currentVault: Vault | null;
  setCurrentVault: (vault: Vault | null) => void;

  // User
  userId: string | null;
  setUserId: (userId: string | null) => void;

  // Search
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  searchResults: SearchResult[];
  setSearchResults: (results: SearchResult[]) => void;

  // UI state
  isSidebarOpen: boolean;
  toggleSidebar: () => void;

  // Documents
  selectedDocument: Document | null;
  setSelectedDocument: (doc: Document | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  // Vault
  currentVault: null,
  setCurrentVault: (vault) => set({ currentVault: vault }),

  // User
  userId: null,
  setUserId: (userId) => set({ userId }),

  // Search
  searchQuery: '',
  setSearchQuery: (query) => set({ searchQuery: query }),
  searchResults: [],
  setSearchResults: (results) => set({ searchResults: results }),

  // UI
  isSidebarOpen: true,
  toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),

  // Document
  selectedDocument: null,
  setSelectedDocument: (doc) => set({ selectedDocument: doc }),
}));
