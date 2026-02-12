import axios, { AxiosError, AxiosResponse } from 'axios';
import { useAuthStore } from '../stores/authStore';
import { getApiUrl } from '../utils/config';
import { getCsrfToken, getCsrfHeaderName } from '../utils/csrf';

const API_BASE_URL = getApiUrl();

// API Error interface for proper typing
export interface ApiErrorResponse {
  detail?: string | any;
  message?: string | any;
}

export interface ApiError extends AxiosError<ApiErrorResponse> { }

// Type definitions for API requests
export interface TenantUpdate {
  name?: string;
  domain?: string;
  settings?: Record<string, unknown>;
}

export interface TenantSettings {
  theme?: string;
  features?: string[];
  limits?: Record<string, number>;
  [key: string]: unknown;
}

export interface UserData {
  email: string;
  password?: string;
  role?: string;
  full_name?: string;
}

export interface UserUpdate {
  email?: string;
  full_name?: string;
  is_active?: boolean;
}

export interface AwsCredentialsCreate {
  access_key_id: string;
  secret_access_key: string;
  region: string;
  description?: string;
}

export interface AwsCredentialsUpdate {
  access_key_id?: string;
  secret_access_key?: string;
  region?: string;
  description?: string;
  is_active?: boolean;
}

// Create axios instance with timeout
export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Request interceptor to add auth token and CSRF token
api.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().token;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    // Add CSRF token for state-changing operations
    if (config.method && ['post', 'put', 'patch', 'delete'].includes(config.method.toLowerCase())) {
      config.headers[getCsrfHeaderName()] = getCsrfToken();
    }
    
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle auth errors and common error cases
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError<ApiErrorResponse>) => {
    if (!error.response) {
      console.error('Network error: Please check your connection');
      return Promise.reject(error);
    }
    const status = error.response.status;
    switch (status) {
      case 401:
        useAuthStore.getState().logout();
        if (window.location.pathname !== '/login') {
          window.history.pushState({}, '', '/login');
          window.dispatchEvent(new PopStateEvent('popstate'));
        }
        break;
      case 403:
        console.error('Access forbidden');
        break;
      case 500:
        console.error('Server error');
        break;
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: async (email: string, password: string) => {
    const response = await api.post('/auth/login', {
      email,
      password,
    });
    return response.data;
  },

  register: async (email: string, password: string, fullName?: string, organizationName?: string) => {
    const response = await api.post('/auth/register', {
      email,
      password,
      full_name: fullName,
      organization_name: organizationName,
    });
    return response.data;
  },

  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  createApiKey: async (name: string, permissions: string[]) => {
    const response = await api.post('/auth/api-keys', {
      name,
      permissions,
    });
    return response.data;
  },

  listApiKeys: async () => {
    const response = await api.get('/auth/api-keys');
    return response.data;
  },

  revokeApiKey: async (keyId: string) => {
    const response = await api.delete(`/auth/api-keys/${keyId}`);
    return response.data;
  },
};

// Tenant API
export const tenantApi = {
  getCurrentTenant: async () => {
    const response = await api.get('/tenants/me');
    return response.data;
  },

  updateTenant: async (updates: TenantUpdate) => {
    const response = await api.put('/tenants/me', updates);
    return response.data;
  },

  getTenantSettings: async () => {
    const response = await api.get('/tenants/me/settings');
    return response.data;
  },

  updateTenantSettings: async (settings: TenantSettings) => {
    const response = await api.put('/tenants/me/settings', settings);
    return response.data;
  },
};

// User API
export const userApi = {
  getCurrentUser: async () => {
    const response = await api.get('/users/me');
    return response.data;
  },

  listUsers: async (params?: { skip?: number; limit?: number; role?: string }) => {
    const response = await api.get('/users', { params });
    return response.data;
  },

  createUser: async (userData: UserData) => {
    const response = await api.post('/users', userData);
    return response.data;
  },

  updateUser: async (userId: string, updates: UserUpdate) => {
    const response = await api.put(`/users/${userId}`, updates);
    return response.data;
  },

  deleteUser: async (userId: string) => {
    const response = await api.delete(`/users/${userId}`);
    return response.data;
  },

  changeUserRole: async (userId: string, newRole: string) => {
    const response = await api.put(`/users/${userId}/role`, { new_role: newRole });
    return response.data;
  },
};

// Courses API
export interface CourseCreate {
  title: string;
  description?: string;
  subject: string;
  grade_level: string;
  content?: object;
}

export interface CourseUpdate {
  title?: string;
  description?: string;
  subject?: string;
  grade_level?: string;
  content?: object;
  is_published?: boolean;
}

export const courseApi = {
  listCourses: async (params?: { skip?: number; limit?: number; subject?: string; published_only?: boolean }) => {
    const response = await api.get('/courses', { params });
    return response.data;
  },

  getCourse: async (courseId: string) => {
    const response = await api.get(`/courses/${courseId}`);
    return response.data;
  },

  createCourse: async (courseData: CourseCreate) => {
    const response = await api.post('/courses', courseData);
    return response.data;
  },

  updateCourse: async (courseId: string, updates: CourseUpdate) => {
    const response = await api.put(`/courses/${courseId}`, updates);
    return response.data;
  },

  deleteCourse: async (courseId: string) => {
    const response = await api.delete(`/courses/${courseId}`);
    return response.data;
  },

  publishCourse: async (courseId: string) => {
    const response = await api.post(`/courses/${courseId}/publish`);
    return response.data;
  },

  unpublishCourse: async (courseId: string) => {
    const response = await api.post(`/courses/${courseId}/unpublish`);
    return response.data;
  },
};

// AWS Configuration API
export const awsConfigApi = {
  createCredentials: async (data: AwsCredentialsCreate) => {
    const response = await api.post('/aws-config/credentials', data);
    return response.data;
  },

  listCredentials: async () => {
    const response = await api.get('/aws-config/credentials');
    return response.data;
  },

  getCredentials: async (id: string) => {
    const response = await api.get(`/aws-config/credentials/${id}`);
    return response.data;
  },

  updateCredentials: async (id: string, data: AwsCredentialsUpdate) => {
    const response = await api.put(`/aws-config/credentials/${id}`, data);
    return response.data;
  },

  deleteCredentials: async (id: string) => {
    const response = await api.delete(`/aws-config/credentials/${id}`);
    return response.data;
  },

  testCredentials: async (data: AwsCredentialsCreate) => {
    const response = await api.post('/aws-config/credentials/test', data);
    return response.data;
  },

  getActiveCredentialsStatus: async () => {
    const response = await api.get('/aws-config/credentials/active/current');
    return response.data;
  },
};

// AI Service Types
export interface AIUsageSummary {
  tenant_id: string;
  period: string;
  total_ai_calls: number;
  total_tokens_used: number;
  total_cost: number;
  avatar_generations?: number;
  service_breakdown: Record<string, {
    calls: number;
    cost: number;
    tokens?: number;
  }>;
  budget_utilization: number;
  rate_limit_hits: number;
  trends?: {
    calls?: 'increasing' | 'decreasing' | 'stable';
    tokens?: 'increasing' | 'decreasing' | 'stable';
    cost?: 'increasing' | 'decreasing' | 'stable';
  };
}

export interface AIServiceHealth {
  service: string;
  status: 'healthy' | 'degraded' | 'down';
  response_time_ms?: number;
  error_message?: string;
  last_checked: string;
  fallback_active?: boolean;
  fallback_service?: string;
}

export interface AIConfig {
  tenant_id: string;
  gemini_model: string;
  gemini_temperature: number;
  gemini_max_tokens: number;
  deepgram_model: string;
  cartesia_voice_id?: string;
  hedra_character_id?: string;
  max_ai_calls_per_hour: number;
  max_tokens_per_month: number;
  max_avatar_generations_per_day: number;
  monthly_ai_budget: number;
  fallback_enabled: boolean;
  fallback_config?: Record<string, string>;
}

export interface AIConfigUpdate {
  gemini_model?: string;
  gemini_temperature?: number;
  gemini_max_tokens?: number;
  deepgram_model?: string;
  cartesia_voice_id?: string;
  hedra_character_id?: string;
  max_ai_calls_per_hour?: number;
  max_tokens_per_month?: number;
  max_avatar_generations_per_day?: number;
  monthly_ai_budget?: number;
  fallback_enabled?: boolean;
  fallback_config?: Record<string, string>;
}

export interface ABTestConfig {
  id: string;
  name: string;
  service: 'gemini' | 'deepgram' | 'cartesia' | 'hedra';
  variant_a: {
    model: string;
    temperature?: number;
    [key: string]: unknown;
  };
  variant_b: {
    model: string;
    temperature?: number;
    [key: string]: unknown;
  };
  traffic_split: number;
  status: 'active' | 'completed' | 'paused';
  created_at?: string;
  results?: {
    variant_a_requests: number;
    variant_b_requests: number;
    variant_a_avg_latency?: number;
    variant_b_avg_latency?: number;
    variant_a_success_rate?: number;
    variant_b_success_rate?: number;
    winner?: 'a' | 'b' | 'inconclusive';
  };
}

export interface CostAlert {
  id: string;
  tenant_id: string;
  threshold_percent: number;
  enabled: boolean;
  notification_channels: ('email' | 'webhook' | 'in_app')[];
  last_triggered?: string;
  created_at: string;
}

// AI API
export const aiApi = {
  // Usage Summary
  getUsageSummary: async (period: string = 'current_month'): Promise<AIUsageSummary> => {
    const response = await api.get('/ai/usage-summary', { params: { period } });
    return response.data;
  },

  // AI Configuration
  getConfig: async (): Promise<AIConfig> => {
    const response = await api.get('/ai/config');
    return response.data;
  },

  updateConfig: async (updates: AIConfigUpdate): Promise<AIConfig> => {
    const response = await api.put('/ai/config', updates);
    return response.data;
  },

  // Service Health
  getServiceHealth: async (): Promise<AIServiceHealth[]> => {
    const response = await api.get('/ai/health');
    return response.data;
  },

  // A/B Testing
  getABTests: async (): Promise<ABTestConfig[]> => {
    const response = await api.get('/ai/ab-tests');
    return response.data;
  },

  createABTest: async (test: Omit<ABTestConfig, 'id' | 'created_at' | 'results'>): Promise<ABTestConfig> => {
    const response = await api.post('/ai/ab-tests', test);
    return response.data;
  },

  updateABTest: async (testId: string, updates: Partial<ABTestConfig>): Promise<ABTestConfig> => {
    const response = await api.put(`/ai/ab-tests/${testId}`, updates);
    return response.data;
  },

  endABTest: async (testId: string): Promise<ABTestConfig> => {
    const response = await api.post(`/ai/ab-tests/${testId}/end`);
    return response.data;
  },

  // Cost Alerts
  getCostAlerts: async (): Promise<CostAlert[]> => {
    const response = await api.get('/ai/cost-alerts');
    return response.data;
  },

  createCostAlert: async (alert: Omit<CostAlert, 'id' | 'tenant_id' | 'created_at' | 'last_triggered'>): Promise<CostAlert> => {
    const response = await api.post('/ai/cost-alerts', alert);
    return response.data;
  },

  updateCostAlert: async (alertId: string, updates: Partial<CostAlert>): Promise<CostAlert> => {
    const response = await api.put(`/ai/cost-alerts/${alertId}`, updates);
    return response.data;
  },

  deleteCostAlert: async (alertId: string): Promise<void> => {
    await api.delete(`/ai/cost-alerts/${alertId}`);
  },

  // Fallback Configuration
  getFallbackConfig: async (): Promise<Record<string, string>> => {
    const response = await api.get('/ai/fallback-config');
    return response.data;
  },

  updateFallbackConfig: async (config: Record<string, string>): Promise<Record<string, string>> => {
    const response = await api.put('/ai/fallback-config', config);
    return response.data;
  },

  // Trigger manual failover test
  testFallback: async (service: string): Promise<{ success: boolean; message: string }> => {
    const response = await api.post('/ai/test-fallback', { service });
    return response.data;
  },
};