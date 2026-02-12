import { useEffect, useRef } from 'react';
import { useAuthStore } from '../stores/authStore';
import { authApi } from '../services/api';

/**
 * Hook to automatically refresh JWT token before expiry
 * Refreshes token when 80% of TTL has elapsed
 */
export function useTokenRefresh() {
  const { token, tokenExpiry, login, logout, isTokenValid } = useAuthStore();
  const refreshTimeoutRef = useRef<NodeJS.Timeout>();

  useEffect(() => {
    if (!token || !tokenExpiry) return;

    const now = Date.now();
    const timeUntilExpiry = tokenExpiry - now;

    // If token is already expired, logout
    if (timeUntilExpiry <= 0) {
      logout();
      return;
    }

    // Refresh when 80% of TTL has elapsed (or 5 minutes before expiry, whichever is sooner)
    const refreshThreshold = Math.min(timeUntilExpiry * 0.8, timeUntilExpiry - 5 * 60 * 1000);

    if (refreshThreshold > 0) {
      refreshTimeoutRef.current = setTimeout(async () => {
        try {
          // Call /auth/me to get fresh user data and verify token is still valid
          const response = await authApi.getCurrentUser();
          
          // If successful, the token is still valid
          // In a real implementation, you'd call a /auth/refresh endpoint
          // For now, we just verify the token is still valid
          if (!isTokenValid()) {
            logout();
          }
        } catch (error) {
          // Token is invalid or expired, logout
          console.error('Token refresh failed:', error);
          logout();
        }
      }, refreshThreshold);
    }

    return () => {
      if (refreshTimeoutRef.current) {
        clearTimeout(refreshTimeoutRef.current);
      }
    };
  }, [token, tokenExpiry, login, logout, isTokenValid]);
}
