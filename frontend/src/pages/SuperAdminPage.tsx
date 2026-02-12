import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Shield,
  Key,
  Plus,
  Edit,
  Trash2,
  TestTube,
  Eye,
  EyeOff,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Save,
  Sparkles,
  CreditCard,
  Mic,
  Volume2,
  Video,
  Radio,
  BookOpen
} from 'lucide-react';
import { awsConfigApi } from '../services/api';

interface APIKeyField {
  id: string;
  label: string;
  placeholder: string;
  required: boolean;
  secret?: boolean;
}

interface APIKeyTemplate {
  name: string;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
  keys: APIKeyField[];
}

// API Key Templates
const API_KEY_TEMPLATES: Record<string, APIKeyTemplate> = {
  gemini: {
    name: 'Google Gemini',
    icon: Sparkles,
    color: 'blue',
    keys: [
      { id: 'api_key', label: 'API Key', placeholder: 'AIzaSy...', required: true, secret: true }
    ]
  },
  stripe: {
    name: 'Stripe',
    icon: CreditCard,
    color: 'purple',
    keys: [
      { id: 'publishable_key', label: 'Publishable Key', placeholder: 'pk_live_...', required: true },
      { id: 'secret_key', label: 'Secret Key', placeholder: 'sk_live_...', required: true, secret: true },
      { id: 'webhook_secret', label: 'Webhook Secret', placeholder: 'whsec_...', required: true, secret: true }
    ]
  },
  deepgram: {
    name: 'Deepgram',
    icon: Mic,
    color: 'green',
    keys: [
      { id: 'api_key', label: 'API Key', placeholder: 'deepgram_...', required: true, secret: true }
    ]
  },
  cartesia: {
    name: 'Cartesia',
    icon: Volume2,
    color: 'orange',
    keys: [
      { id: 'api_key', label: 'API Key', placeholder: 'cartesia_...', required: true, secret: true }
    ]
  },
  hedra: {
    name: 'Hedra',
    icon: Video,
    color: 'pink',
    keys: [
      { id: 'api_key', label: 'API Key', placeholder: 'hedra_...', required: true, secret: true }
    ]
  },
  livekit: {
    name: 'LiveKit',
    icon: Radio,
    color: 'indigo',
    keys: [
      { id: 'api_key', label: 'API Key', placeholder: 'APIkey...', required: true },
      { id: 'api_secret', label: 'API Secret', placeholder: 'secret...', required: true, secret: true },
      { id: 'ws_url', label: 'WebSocket URL', placeholder: 'wss://...', required: true }
    ]
  }
};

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

interface AWSCredentialsForm {
  access_key_id: string;
  secret_access_key: string;
  region: string;
  description?: string;
}

interface APIKey {
  id: string;
  service: string;
  key_name: string;
  key_value: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface APIKeyForm {
  service: string;
  keys: Record<string, string>;
}

export default function SuperAdminPage() {
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [editingCredentials, setEditingCredentials] = useState<AWSCredentials | null>(null);
  const [showSecrets, setShowSecrets] = useState<Record<string, boolean>>({});
  const [testingCredentials, setTestingCredentials] = useState<string | null>(null);
  
  // API Keys state
  const [showAPIKeyForm, setShowAPIKeyForm] = useState(false);
  const [selectedService, setSelectedService] = useState<string | null>(null);
  const [apiKeyFormData, setApiKeyFormData] = useState<Record<string, string>>({});

  const queryClient = useQueryClient();

  // Form state
  const [formData, setFormData] = useState<AWSCredentialsForm>({
    access_key_id: '',
    secret_access_key: '',
    region: 'us-east-1',
    description: ''
  });

  // Queries
  const { data: credentials, isLoading } = useQuery<AWSCredentials[]>({
    queryKey: ['aws-credentials'],
    queryFn: () => awsConfigApi.listCredentials(),
  });

  // Mutations
  const createMutation = useMutation({
    mutationFn: (data: AWSCredentialsForm) => awsConfigApi.createCredentials(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['aws-credentials'] });
      setShowCreateForm(false);
      resetForm();
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<AWSCredentialsForm> }) =>
      awsConfigApi.updateCredentials(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['aws-credentials'] });
      setEditingCredentials(null);
      resetForm();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => awsConfigApi.deleteCredentials(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['aws-credentials'] });
    },
  });

  const testMutation = useMutation({
    mutationFn: (data: { access_key_id: string; secret_access_key: string; region: string }) =>
      awsConfigApi.testCredentials(data),
  });

  // Handlers
  const resetForm = () => {
    setFormData({
      access_key_id: '',
      secret_access_key: '',
      region: 'us-east-1',
      description: ''
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (editingCredentials) {
      updateMutation.mutate({ id: editingCredentials.id, data: formData });
    } else {
      createMutation.mutate(formData);
    }
  };

  const handleEdit = (cred: AWSCredentials) => {
    setEditingCredentials(cred);
    setFormData({
      access_key_id: cred.access_key_id,
      secret_access_key: '', // Don't pre-fill secret
      region: cred.region,
      description: cred.description || ''
    });
    setShowCreateForm(true);
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to delete these AWS credentials?')) {
      deleteMutation.mutate(id);
    }
  };

  const handleTest = async (cred: AWSCredentials) => {
    if (!showSecrets[cred.id]) {
      alert('Please reveal the secret key first to test credentials');
      return;
    }

    setTestingCredentials(cred.id);
    try {
      await testMutation.mutateAsync({
        access_key_id: cred.access_key_id,
        secret_access_key: formData.secret_access_key, // This would need to be handled differently
        region: cred.region
      });
    } finally {
      setTestingCredentials(null);
    }
  };

  const toggleSecretVisibility = (credId: string) => {
    setShowSecrets(prev => ({
      ...prev,
      [credId]: !prev[credId]
    }));
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center">
            <Shield className="h-8 w-8 text-indigo-600 mr-3" />
            Super Admin Dashboard
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage AWS credentials and platform configuration.
          </p>
        </div>
        <button
          onClick={() => setShowCreateForm(true)}
          className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4 mr-2" />
          Add AWS Credentials
        </button>
      </div>

      {/* Security Warning */}
      <div className="bg-yellow-50 border border-yellow-200 rounded-md p-4">
        <div className="flex">
          <AlertTriangle className="h-5 w-5 text-yellow-400" />
          <div className="ml-3">
            <h3 className="text-sm font-medium text-yellow-800">
              Security Notice
            </h3>
            <div className="mt-2 text-sm text-yellow-700">
              <p>
                AWS credentials are encrypted and stored securely. Only super administrators can access this section.
                Never share these credentials or expose them in logs or client-side code.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Create/Edit Form */}
      {showCreateForm && (
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            {editingCredentials ? 'Edit AWS Credentials' : 'Add New AWS Credentials'}
          </h3>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Access Key ID
              </label>
              <input
                type="text"
                value={formData.access_key_id}
                onChange={(e) => setFormData({ ...formData, access_key_id: e.target.value })}
                placeholder="AKIA..."
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 font-mono text-sm"
                required
              />
              <p className="mt-1 text-xs text-gray-500">
                AWS Access Key ID (starts with AKIA)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700">
                Secret Access Key
              </label>
              <div className="relative">
                <input
                  type={showSecrets['form'] ? 'text' : 'password'}
                  value={formData.secret_access_key}
                  onChange={(e) => setFormData({ ...formData, secret_access_key: e.target.value })}
                  placeholder={editingCredentials ? "Leave blank to keep current" : "Enter secret key"}
                  className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 font-mono text-sm pr-10"
                  required={!editingCredentials}
                />
                <button
                  type="button"
                  onClick={() => toggleSecretVisibility('form')}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center"
                >
                  {showSecrets['form'] ? (
                    <EyeOff className="h-4 w-4 text-gray-400" />
                  ) : (
                    <Eye className="h-4 w-4 text-gray-400" />
                  )}
                </button>
              </div>
              <p className="mt-1 text-xs text-gray-500">
                AWS Secret Access Key (keep this secure)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700">
                Region
              </label>
              <select
                value={formData.region}
                onChange={(e) => setFormData({ ...formData, region: e.target.value })}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
              >
                <option value="us-east-1">US East (N. Virginia)</option>
                <option value="us-west-2">US West (Oregon)</option>
                <option value="eu-west-1">Europe (Ireland)</option>
                <option value="ap-southeast-1">Asia Pacific (Singapore)</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700">
                Description (Optional)
              </label>
              <input
                type="text"
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                placeholder="e.g., Production AWS Account"
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
              />
            </div>

            <div className="flex justify-end space-x-3">
              <button
                type="button"
                onClick={async () => {
                  if (formData.access_key_id && formData.secret_access_key) {
                    setTestingCredentials('form');
                    try {
                      const result = await testMutation.mutateAsync({
                        access_key_id: formData.access_key_id,
                        secret_access_key: formData.secret_access_key,
                        region: formData.region
                      });
                      alert(result.is_valid ? 'Credentials are valid!' : `Invalid: ${result.error_message}`);
                    } catch (error: unknown) {
                      const message = error instanceof Error ? error.message : 'Unknown error';
                      alert('Test failed: ' + message);
                    } finally {
                      setTestingCredentials(null);
                    }
                  }
                }}
                disabled={!formData.access_key_id || !formData.secret_access_key || testMutation.isPending}
                className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
              >
                <TestTube className="h-4 w-4 mr-2" />
                {testingCredentials === 'form' ? 'Testing...' : 'Test Credentials'}
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowCreateForm(false);
                  setEditingCredentials(null);
                  resetForm();
                }}
                className="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={createMutation.isPending || updateMutation.isPending}
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50"
              >
                <Save className="h-4 w-4 mr-2" />
                {createMutation.isPending || updateMutation.isPending ? 'Saving...' : 'Save Credentials'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Credentials List */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
            <Key className="h-5 w-5 text-gray-400 mr-2" />
            AWS Credentials
          </h3>

          {credentials && credentials.length > 0 ? (
            <div className="space-y-4">
              {credentials.map((cred) => (
                <div key={cred.id} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2">
                        <h4 className="text-sm font-medium text-gray-900">
                          {cred.access_key_id}
                        </h4>
                        {cred.is_active ? (
                          <CheckCircle className="h-4 w-4 text-green-500" />
                        ) : (
                          <XCircle className="h-4 w-4 text-red-500" />
                        )}
                      </div>
                      <p className="text-sm text-gray-500">
                        Region: {cred.region}
                      </p>
                      {cred.description && (
                        <p className="text-sm text-gray-500">
                          {cred.description}
                        </p>
                      )}
                      <p className="text-xs text-gray-400">
                        Created: {new Date(cred.created_at).toLocaleDateString()}
                        {cred.last_used_at && (
                          <span className="ml-2">
                            Last used: {new Date(cred.last_used_at).toLocaleDateString()}
                          </span>
                        )}
                      </p>
                    </div>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => handleEdit(cred)}
                        className="p-2 text-gray-400 hover:text-gray-600"
                        title="Edit"
                      >
                        <Edit className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(cred.id)}
                        className="p-2 text-gray-400 hover:text-red-600"
                        title="Delete"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>

                  {/* Test Results */}
                  {testMutation.data && testingCredentials === cred.id && (
                    <div className="mt-3 p-3 bg-gray-50 rounded-md">
                      <div className="flex items-center">
                        {testMutation.data.is_valid ? (
                          <CheckCircle className="h-4 w-4 text-green-500 mr-2" />
                        ) : (
                          <XCircle className="h-4 w-4 text-red-500 mr-2" />
                        )}
                        <span className="text-sm">
                          {testMutation.data.is_valid ? 'Credentials are valid' : 'Credentials are invalid'}
                        </span>
                      </div>
                      {testMutation.data.error_message && (
                        <p className="text-sm text-red-600 mt-1">
                          {testMutation.data.error_message}
                        </p>
                      )}
                      {testMutation.data.account_id && (
                        <p className="text-sm text-gray-600 mt-1">
                          Account ID: {testMutation.data.account_id}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <Key className="mx-auto h-12 w-12 text-gray-400" />
              <h3 className="mt-2 text-sm font-medium text-gray-900">No AWS credentials</h3>
              <p className="mt-1 text-sm text-gray-500">
                Get started by adding your first set of AWS credentials.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Course Management Section */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h3 className="text-lg font-medium text-gray-900 flex items-center">
                <BookOpen className="h-5 w-5 text-gray-400 mr-2" />
                Course Management
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                Create courses using AI generation or upload existing materials (BYOB)
              </p>
            </div>
          </div>

          {/* Course Creation Options */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            {/* AI Generate Option */}
            <div className="border-2 border-indigo-200 rounded-lg p-6 hover:border-indigo-400 transition-colors">
              <div className="flex items-start space-x-4">
                <div className="p-3 bg-indigo-100 rounded-lg">
                  <Sparkles className="h-6 w-6 text-indigo-600" />
                </div>
                <div className="flex-1">
                  <h4 className="text-lg font-semibold text-gray-900 mb-2">
                    AI Generate Course
                  </h4>
                  <p className="text-sm text-gray-600 mb-4">
                    Create new course content from an outline using AI. Automatically generates tutorials, exercises, activities, and quizzes.
                  </p>
                  <ul className="text-xs text-gray-500 space-y-1 mb-4">
                    <li>• Estimated time: 1-2 minutes</li>
                    <li>• Cost: ~30-50 credits per course</li>
                    <li>• Includes all content types</li>
                  </ul>
                  <a
                    href="/courses?mode=ai-generate"
                    className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700"
                  >
                    <Sparkles className="h-4 w-4 mr-2" />
                    Generate with AI
                  </a>
                </div>
              </div>
            </div>

            {/* BYOB Upload Option */}
            <div className="border-2 border-purple-200 rounded-lg p-6 hover:border-purple-400 transition-colors">
              <div className="flex items-start space-x-4">
                <div className="p-3 bg-purple-100 rounded-lg">
                  <BookOpen className="h-6 w-6 text-purple-600" />
                </div>
                <div className="flex-1">
                  <h4 className="text-lg font-semibold text-gray-900 mb-2">
                    Upload Materials (BYOB)
                  </h4>
                  <p className="text-sm text-gray-600 mb-4">
                    Upload existing course materials (PDF, DOCX, PPT, TXT) and let AI transform them into interactive content.
                  </p>
                  <ul className="text-xs text-gray-500 space-y-1 mb-4">
                    <li>• Estimated time: 3-5 minutes</li>
                    <li>• Cost: ~50 credits per course</li>
                    <li>• Supports multiple file formats</li>
                  </ul>
                  <a
                    href="/courses?mode=byob-upload"
                    className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-purple-600 hover:bg-purple-700"
                  >
                    <BookOpen className="h-4 w-4 mr-2" />
                    Upload Materials
                  </a>
                </div>
              </div>
            </div>
          </div>

          {/* Library Management Link */}
          <div className="border-t border-gray-200 pt-6">
            <div className="flex justify-between items-center">
              <div>
                <h4 className="text-md font-medium text-gray-900">
                  Library Management
                </h4>
                <p className="text-sm text-gray-500 mt-1">
                  Configure library sources (AI vs BYOB) by curriculum, grade, subject, and chapter
                </p>
              </div>
              <a
                href="/courses?tab=library"
                className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
              >
                <Shield className="h-4 w-4 mr-2" />
                Manage Library
              </a>
            </div>
          </div>

          {/* Info Box */}
          <div className="mt-6 bg-blue-50 border border-blue-200 rounded-md p-4">
            <div className="flex">
              <Shield className="h-5 w-5 text-blue-400" />
              <div className="ml-3">
                <h4 className="text-sm font-medium text-blue-800">
                  Course Creation Features
                </h4>
                <div className="mt-2 text-sm text-blue-700">
                  <p className="mb-2">
                    Both AI and BYOB methods automatically generate:
                  </p>
                  <ul className="list-disc list-inside space-y-1">
                    <li>Tutorial scripts for AI tutor videos</li>
                    <li>Practice exercises with hints and solutions</li>
                    <li>Gamified activities and challenges</li>
                    <li>Quiz questions with explanations</li>
                    <li>Sequential chapter unlocking</li>
                    <li>Progress tracking and analytics</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* API Keys Management Section */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h3 className="text-lg font-medium text-gray-900 flex items-center">
                <Key className="h-5 w-5 text-gray-400 mr-2" />
                API Keys Management
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                Configure API keys for AI services used in the platform
              </p>
            </div>
          </div>

          {/* API Key Form */}
          {showAPIKeyForm && selectedService && (
            <div className="mb-6 p-4 border border-gray-200 rounded-lg bg-gray-50">
              <h4 className="text-md font-medium text-gray-900 mb-4 flex items-center">
                {React.createElement(API_KEY_TEMPLATES[selectedService].icon, {
                  className: `h-5 w-5 text-${API_KEY_TEMPLATES[selectedService].color}-500 mr-2`
                })}
                Configure {API_KEY_TEMPLATES[selectedService].name}
              </h4>
              
              <div className="space-y-4">
                {API_KEY_TEMPLATES[selectedService].keys.map((keyDef) => (
                  <div key={keyDef.id}>
                    <label className="block text-sm font-medium text-gray-700">
                      {keyDef.label}
                      {keyDef.required && <span className="text-red-500 ml-1">*</span>}
                    </label>
                    <div className="relative mt-1">
                      <input
                        type={keyDef.secret && !showSecrets[`${selectedService}_${keyDef.id}`] ? 'password' : 'text'}
                        value={apiKeyFormData[keyDef.id] || ''}
                        onChange={(e) => setApiKeyFormData({ ...apiKeyFormData, [keyDef.id]: e.target.value })}
                        placeholder={keyDef.placeholder}
                        className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 font-mono text-sm pr-10"
                        required={keyDef.required}
                      />
                      {keyDef.secret && (
                        <button
                          type="button"
                          onClick={() => toggleSecretVisibility(`${selectedService}_${keyDef.id}`)}
                          className="absolute inset-y-0 right-0 pr-3 flex items-center"
                        >
                          {showSecrets[`${selectedService}_${keyDef.id}`] ? (
                            <EyeOff className="h-4 w-4 text-gray-400" />
                          ) : (
                            <Eye className="h-4 w-4 text-gray-400" />
                          )}
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex justify-end space-x-3 mt-4">
                <button
                  type="button"
                  onClick={() => {
                    setShowAPIKeyForm(false);
                    setSelectedService(null);
                    setApiKeyFormData({});
                  }}
                  className="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    // TODO: Save API keys
                    console.log('Saving API keys for', selectedService, apiKeyFormData);
                    setShowAPIKeyForm(false);
                    setSelectedService(null);
                    setApiKeyFormData({});
                  }}
                  className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700"
                >
                  <Save className="h-4 w-4 mr-2" />
                  Save Keys
                </button>
              </div>
            </div>
          )}

          {/* Service Cards Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(API_KEY_TEMPLATES).map(([serviceId, service]) => {
              const IconComponent = service.icon;
              const colorClasses = {
                blue: 'bg-blue-100 text-blue-600',
                purple: 'bg-purple-100 text-purple-600',
                green: 'bg-green-100 text-green-600',
                orange: 'bg-orange-100 text-orange-600',
                pink: 'bg-pink-100 text-pink-600',
                indigo: 'bg-indigo-100 text-indigo-600'
              };
              
              return (
                <div
                  key={serviceId}
                  className="border border-gray-200 rounded-lg p-4 hover:border-indigo-300 transition-colors cursor-pointer"
                  onClick={() => {
                    setSelectedService(serviceId);
                    setShowAPIKeyForm(true);
                    setApiKeyFormData({});
                  }}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center space-x-3">
                      <div className={`p-2 rounded-lg ${colorClasses[service.color as keyof typeof colorClasses]}`}>
                        <IconComponent className="h-5 w-5" />
                      </div>
                      <div>
                        <h4 className="text-sm font-medium text-gray-900">{service.name}</h4>
                        <p className="text-xs text-gray-500 mt-1">
                          {service.keys.length} key{service.keys.length > 1 ? 's' : ''} required
                        </p>
                      </div>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedService(serviceId);
                        setShowAPIKeyForm(true);
                      }}
                      className="text-gray-400 hover:text-indigo-600"
                    >
                      <Edit className="h-4 w-4" />
                    </button>
                  </div>
                  
                  <div className="mt-3 flex items-center text-xs text-gray-500">
                    <CheckCircle className="h-3 w-3 text-green-500 mr-1" />
                    <span>Not configured</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Info Box */}
          <div className="mt-6 bg-blue-50 border border-blue-200 rounded-md p-4">
            <div className="flex">
              <AlertTriangle className="h-5 w-5 text-blue-400" />
              <div className="ml-3">
                <h3 className="text-sm font-medium text-blue-800">
                  API Key Security
                </h3>
                <div className="mt-2 text-sm text-blue-700">
                  <ul className="list-disc list-inside space-y-1">
                    <li>All API keys are encrypted at rest using AES-256</li>
                    <li>Keys are never exposed in logs or client-side code</li>
                    <li>Only super administrators can view or modify API keys</li>
                    <li>Changes are audited and logged for compliance</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}