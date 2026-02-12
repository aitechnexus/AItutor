import { useCallback } from 'react';
import { api } from '../services/api';

export type AuditAction = 
  | 'user_created'
  | 'user_updated'
  | 'user_deleted'
  | 'course_created'
  | 'course_updated'
  | 'course_deleted'
  | 'avatar_created'
  | 'avatar_deleted'
  | 'session_started'
  | 'session_ended'
  | 'settings_updated'
  | 'billing_updated'
  | 'aws_credentials_updated';

interface AuditLogEntry {
  action: AuditAction;
  details?: Record<string, any>;
  timestamp?: string;
}

/**
 * Hook for client-side audit logging
 * Logs sensitive actions to backend for compliance and debugging
 */
export function useAuditLog() {
  const logAction = useCallback(async (action: AuditAction, details?: Record<string, any>) => {
    try {
      const entry: AuditLogEntry = {
        action,
        details,
        timestamp: new Date().toISOString(),
      };

      // Send to backend audit log endpoint
      // Note: This is fire-and-forget, we don't want to block UI on audit failures
      api.post('/audit-log', entry).catch((error) => {
        console.error('Audit log failed:', error);
        // Don't throw - audit logging should never break the UI
      });

      // Also log to console in development
      if (import.meta.env.DEV) {
        console.log('[AUDIT]', action, details);
      }
    } catch (error) {
      // Silently fail - audit logging should never break the UI
      console.error('Audit log error:', error);
    }
  }, []);

  return { logAction };
}
