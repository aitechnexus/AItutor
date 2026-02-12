/**
 * Application configuration utilities
 */

/**
 * Get the API base URL from environment variables
 */
export function getApiUrl(): string {
  return (
    import.meta.env.VITE_API_URL ||
    import.meta.env.VITE_BACKEND_URL ||
    'http://localhost:8000'
  );
}

/**
 * Get the LiveKit URL from environment variables
 */
export function getLiveKitUrl(): string {
  return import.meta.env.VITE_LIVEKIT_URL || '';
}

/**
 * Check if running in development mode
 */
export function isDevelopment(): boolean {
  return import.meta.env.DEV || import.meta.env.VITE_ENVIRONMENT === 'development';
}

/**
 * Check if running in production mode
 */
export function isProduction(): boolean {
  return import.meta.env.PROD || import.meta.env.VITE_ENVIRONMENT === 'production';
}

/**
 * Get environment name
 */
export function getEnvironment(): string {
  return import.meta.env.VITE_ENVIRONMENT || (import.meta.env.DEV ? 'development' : 'production');
}
