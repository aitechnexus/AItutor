/**
 * AWS Configuration API client
 */

interface AWSCredentials {
  id: string;
  access_key_id: string;
  region: string;
  description?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_used_at?: string;
}

interface AWSCredentialsCreate {
  access_key_id: string;
  secret_access_key: string;
  region: string;
  description?: string;
}

interface AWSCredentialsUpdate {
  access_key_id?: string;
  secret_access_key?: string;
  region?: string;
  description?: string;
  is_active?: boolean;
}

interface AWSCredentialsTest {
  access_key_id: string;
  secret_access_key: string;
  region: string;
}

interface AWSCredentialsTestResult {
  is_valid: boolean;
  error_message?: string;
  permissions?: string[];
  account_id?: string;
}

class AWSConfigAPI {
  private baseURL: string;

  constructor() {
    this.baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const token = localStorage.getItem('auth_token');
    
    const response = await fetch(`${this.baseURL}/api/v1/aws-config${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(token && { Authorization: `Bearer ${token}` }),
        ...options.headers,
      },
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return response.json();
  }

  async createCredentials(data: AWSCredentialsCreate): Promise<AWSCredentials> {
    return this.request<AWSCredentials>('/credentials', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async listCredentials(): Promise<AWSCredentials[]> {
    return this.request<AWSCredentials[]>('/credentials');
  }

  async getCredentials(id: string): Promise<AWSCredentials> {
    return this.request<AWSCredentials>(`/credentials/${id}`);
  }

  async updateCredentials(id: string, data: AWSCredentialsUpdate): Promise<AWSCredentials> {
    return this.request<AWSCredentials>(`/credentials/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteCredentials(id: string): Promise<{ message: string }> {
    return this.request<{ message: string }>(`/credentials/${id}`, {
      method: 'DELETE',
    });
  }

  async testCredentials(data: AWSCredentialsTest): Promise<AWSCredentialsTestResult> {
    return this.request<AWSCredentialsTestResult>('/credentials/test', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getActiveCredentialsStatus(): Promise<{ has_active_credentials: boolean; message: string }> {
    return this.request<{ has_active_credentials: boolean; message: string }>('/credentials/active/current');
  }
}

export const awsConfigApi = new AWSConfigAPI();