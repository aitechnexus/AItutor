import { useEffect, useRef } from 'react';
import { useAuthStore } from '../stores/authStore';
import { authApi } from '../services/api';

/**
 * Hook to detect role changes on the backend
 * Polls /auth/me every 5 minutes to check if user role has changed
 * Forces logout if role mismatch detected
 */
export function useRoleChangeDetection() {
  // Temporarily disabled for mock testing
  return;
  
  const { user, logout, isAuthenticated } = useAuthStore();
  const intervalRef = useRef<NodeJS.Timeout>();

  useEffect(() => {
    if (!isAuthenticated || !user) return;

    const checkRoleChange = async () => {
      try {
        const response = await authApi.getCurrentUser();
        
        // If role has changed, force logout to get fresh token with new role
        if (response.role !== user.role) {
          console.warn('User role changed on backend. Logging out to refresh permissions.');
          logout();
        }
      } catch (error) {
        // If API call fails, token might be invalid
        console.error('Role check failed:', error);
        // Don't logout on network errors, only on auth errors
        if ((error as any)?.response?.status === 401) {
          logout();
        }
      }
    };

    // Check immediately on mount
    checkRoleChange();

    // Then check every 5 minutes
    intervalRef.current = setInterval(checkRoleChange, 5 * 60 * 1000);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [user, logout, isAuthenticated]);
}
