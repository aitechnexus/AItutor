import { useEffect } from 'react';
import { AxiosError } from 'axios';
import { toast } from '../components/Toast';
import { ApiErrorResponse } from '../services/api';

/**
 * Hook to handle API errors consistently across the application
 */
export function useApiError(error: AxiosError<ApiErrorResponse> | null) {
  useEffect(() => {
    if (!error) return;

    const message = getErrorMessage(error);
    toast.error(message);
  }, [error]);
}

/**
 * Extract user-friendly error message from API error
 */
export function getErrorMessage(error: AxiosError<ApiErrorResponse>): string {
  // Network error
  if (!error.response) {
    return 'Network error. Please check your connection and try again.';
  }

  const status = error.response.status;
  const data = error.response.data;

  // Extract message from response
  if (data?.detail) {
    if (typeof data.detail === 'string') {
      return data.detail;
    }
    if (Array.isArray(data.detail)) {
      return data.detail.map((d: any) => d.msg || d).join(', ');
    }
  }

  if (data?.message) {
    if (typeof data.message === 'string') {
      return data.message;
    }
  }

  // Default messages by status code
  switch (status) {
    case 400:
      return 'Invalid request. Please check your input.';
    case 401:
      return 'Your session has expired. Please log in again.';
    case 403:
      return 'You do not have permission to perform this action.';
    case 404:
      return 'The requested resource was not found.';
    case 409:
      return 'This action conflicts with existing data.';
    case 422:
      return 'Validation error. Please check your input.';
    case 429:
      return 'Too many requests. Please try again later.';
    case 500:
      return 'Server error. Please try again later.';
    case 503:
      return 'Service temporarily unavailable. Please try again later.';
    default:
      return `An error occurred (${status}). Please try again.`;
  }
}

/**
 * Format validation errors for display
 */
export function formatValidationErrors(errors: any[]): string {
  if (!Array.isArray(errors)) return 'Validation error';
  
  return errors
    .map((err) => {
      if (typeof err === 'string') return err;
      const field = err.loc?.join('.') || 'Field';
      if (err.msg) return `${field}: ${err.msg}`;
      return JSON.stringify(err);
    })
    .join('\n');
}
