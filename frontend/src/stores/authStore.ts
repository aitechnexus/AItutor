import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { clearCsrfToken } from '../utils/csrf';

interface User {
  id: string;
  email: string;
  full_name?: string;
  role: string;
  tenant_id?: string;
  tenant_domain?: string;
  subscription_plan?: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  tokenExpiry: number | null;
  isAuthenticated: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
  isTokenValid: () => boolean;
}

// Helper to decode JWT and extract expiry
function getTokenExpiry(token: string): number | null {
  try {
    const payload = token.split('.')[1];
    if (!payload) return null;
    const decoded = JSON.parse(atob(payload));
    return decoded.exp ? decoded.exp * 1000 : null; // Convert to milliseconds
  } catch {
    return null;
  }
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      tokenExpiry: null,
      isAuthenticated: false,

      login: (token: string, user: User) => {
        const expiry = getTokenExpiry(token);
        set({
          user,
          token,
          tokenExpiry: expiry,
          isAuthenticated: true,
        });
      },

      logout: () => {
        clearCsrfToken();
        set({
          user: null,
          token: null,
          tokenExpiry: null,
          isAuthenticated: false,
        });
      },

      isTokenValid: () => {
        const state = get();
        if (!state.token) return false;
        if (!state.tokenExpiry) return true; // If no expiry, assume valid
        return Date.now() < state.tokenExpiry;
      },
    }),
    {
      name: 'auth-storage',
      onRehydrateStorage: () => (state) => {
        // Check if token is expired on rehydration
        if (state && state.tokenExpiry && Date.now() >= state.tokenExpiry) {
          state.logout();
        }
      },
    }
  )
);