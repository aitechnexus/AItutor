import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Video,
  Plus,
  Upload,
  Mic,
  Play,
  Trash2,
  Edit,
  Eye,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Sparkles,
  User,
  Volume2,
  Image as ImageIcon,
  Save,
  X
} from 'lucide-react';

interface Avatar {
  id: string;
  name: string;
  description?: string;
  character_id?: string;
  voice_id?: string;
  photo_urls: string[];
  voice_sample_urls: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
  preview_video_url?: string;
}

interface AvatarForm {
  name: string;
  description: string;
  photos: File[];
  voiceSamples: File[];
}

export default function AvatarStudioPage() {
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [editingAvatar, setEditingAvatar] = useState<Avatar | null>(null);
  const [previewAvatar, setPreviewAvatar] = useState<Avatar | null>(null);
  const [selectedPhotoIndex, setSelectedPhotoIndex] = useState(0);
  const [selectedVoiceIndex, setSelectedVoiceIndex] = useState(0);
  const [formData, setFormData] = useState<AvatarForm>({
    name: '',
    description: '',
    photos: [],
    voiceSamples: []
  });

  const queryClient = useQueryClient();

  // Reset selections when preview avatar changes
  React.useEffect(() => {
    if (previewAvatar) {
      setSelectedPhotoIndex(0);
      setSelectedVoiceIndex(0);
    }
  }, [previewAvatar]);

  // Mock API calls (replace with actual API)
  const { data: avatars, isLoading } = useQuery<Avatar[]>({
    queryKey: ['avatars'],
    queryFn: async () => {
      // Mock data
      return [
        {
          id: '1',
          name: 'Dr. Smith - Science',
          description: 'Friendly science tutor with enthusiasm for physics and chemistry',
          character_id: 'char_123',
          voice_id: 'voice_456',
          photo_urls: [
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=300&h=300&fit=crop'
          ],
          voice_sample_urls: ['sample1.mp3', 'sample2.mp3'],
          is_active: true,
          created_at: '2024-01-15T10:00:00Z',
          updated_at: '2024-01-15T10:00:00Z',
          preview_video_url: 'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4'
        },
        {
          id: '2',
          name: 'Ms. Johnson - Math',
          description: 'Patient math tutor specializing in algebra and geometry',
          character_id: 'char_789',
          voice_id: 'voice_012',
          photo_urls: [
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=300&h=300&fit=crop'
          ],
          voice_sample_urls: ['sample3.mp3', 'sample4.mp3'],
          is_active: true,
          created_at: '2024-01-20T10:00:00Z',
          updated_at: '2024-01-20T10:00:00Z',
          preview_video_url: 'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4'
        }
      ];
    }
  });

  const createMutation = useMutation({
    mutationFn: async (data: AvatarForm) => {
      // Mock API call
      console.log('Creating avatar:', data);
      return { id: Math.random().toString(), ...data };
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['avatars'] });
      setShowCreateForm(false);
      resetForm();
    }
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: string) => {
      console.log('Deleting avatar:', id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['avatars'] });
    }
  });

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      photos: [],
      voiceSamples: []
    });
  };

  const handlePhotoUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFormData({
        ...formData,
        photos: [...formData.photos, ...Array.from(e.target.files)]
      });
    }
  };

  const handleVoiceUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFormData({
        ...formData,
        voiceSamples: [...formData.voiceSamples, ...Array.from(e.target.files)]
      });
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate(formData);
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to delete this avatar?')) {
      deleteMutation.mutate(id);
    }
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
            <Video className="h-8 w-8 text-indigo-600 mr-3" />
            AI Avatar Studio
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Create and manage photorealistic AI tutors for your courses
          </p>
        </div>
        <button
          onClick={() => setShowCreateForm(true)}
          className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4 mr-2" />
          Create Avatar
        </button>
      </div>

      {/* Info Banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
        <div className="flex">
          <Sparkles className="h-5 w-5 text-blue-400" />
          <div className="ml-3">
            <h3 className="text-sm font-medium text-blue-800">
              How Avatar Studio Works
            </h3>
            <div className="mt-2 text-sm text-blue-700">
              <ol className="list-decimal list-inside space-y-1">
                <li>Upload 3-5 photos of your desired avatar appearance</li>
                <li>Upload 2-3 voice samples (30-60 seconds each) for voice cloning</li>
                <li>Our AI generates a photorealistic avatar with lip-sync capabilities</li>
                <li>Preview and activate your avatar for tutoring sessions</li>
              </ol>
            </div>
          </div>
        </div>
      </div>

      {/* Create/Edit Form */}
      {showCreateForm && (
        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg font-medium text-gray-900">
              {editingAvatar ? 'Edit Avatar' : 'Create New Avatar'}
            </h3>
            <button
              onClick={() => {
                setShowCreateForm(false);
                setEditingAvatar(null);
                resetForm();
              }}
              className="text-gray-400 hover:text-gray-600"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Basic Info */}
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Avatar Name
                  <span className="text-red-500 ml-1">*</span>
                </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g., Dr. Smith - Science"
                  className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Description
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Describe the avatar's personality and teaching style..."
                  rows={3}
                  className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
                />
              </div>
            </div>

            {/* Photo Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Avatar Photos
                <span className="text-red-500 ml-1">*</span>
                <span className="text-gray-500 font-normal ml-2">(3-5 photos recommended)</span>
              </label>
              
              <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-400 transition-colors">
                <input
                  type="file"
                  accept="image/*"
                  multiple
                  onChange={handlePhotoUpload}
                  className="hidden"
                  id="photo-upload"
                />
                <label htmlFor="photo-upload" className="cursor-pointer">
                  <ImageIcon className="mx-auto h-12 w-12 text-gray-400" />
                  <p className="mt-2 text-sm text-gray-600">
                    Click to upload photos or drag and drop
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    PNG, JPG up to 10MB each
                  </p>
                </label>
              </div>

              {formData.photos.length > 0 && (
                <div className="mt-4 grid grid-cols-5 gap-4">
                  {formData.photos.map((photo, index) => (
                    <div key={index} className="relative">
                      <img
                        src={URL.createObjectURL(photo)}
                        alt={`Photo ${index + 1}`}
                        className="w-full h-24 object-cover rounded-lg"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          const newPhotos = formData.photos.filter((_, i) => i !== index);
                          setFormData({ ...formData, photos: newPhotos });
                        }}
                        className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-1 hover:bg-red-600"
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Voice Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Voice Samples
                <span className="text-red-500 ml-1">*</span>
                <span className="text-gray-500 font-normal ml-2">(2-3 samples, 30-60 seconds each)</span>
              </label>
              
              <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-400 transition-colors">
                <input
                  type="file"
                  accept="audio/*"
                  multiple
                  onChange={handleVoiceUpload}
                  className="hidden"
                  id="voice-upload"
                />
                <label htmlFor="voice-upload" className="cursor-pointer">
                  <Mic className="mx-auto h-12 w-12 text-gray-400" />
                  <p className="mt-2 text-sm text-gray-600">
                    Click to upload voice samples or drag and drop
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    MP3, WAV up to 50MB each
                  </p>
                </label>
              </div>

              {formData.voiceSamples.length > 0 && (
                <div className="mt-4 space-y-2">
                  {formData.voiceSamples.map((sample, index) => (
                    <div key={index} className="flex items-center justify-between bg-gray-50 p-3 rounded-lg">
                      <div className="flex items-center space-x-3">
                        <Volume2 className="h-5 w-5 text-gray-400" />
                        <span className="text-sm text-gray-700">{sample.name}</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          const newSamples = formData.voiceSamples.filter((_, i) => i !== index);
                          setFormData({ ...formData, voiceSamples: newSamples });
                        }}
                        className="text-red-500 hover:text-red-700"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Submit */}
            <div className="flex justify-end space-x-3">
              <button
                type="button"
                onClick={() => {
                  setShowCreateForm(false);
                  setEditingAvatar(null);
                  resetForm();
                }}
                className="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={createMutation.isPending || formData.photos.length === 0 || formData.voiceSamples.length === 0}
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50"
              >
                <Save className="h-4 w-4 mr-2" />
                {createMutation.isPending ? 'Creating...' : 'Create Avatar'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Avatar Grid */}
      <div className="bg-white shadow rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Your Avatars</h3>

        {avatars && avatars.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {avatars.map((avatar) => (
              <div key={avatar.id} className="border border-gray-200 rounded-lg overflow-hidden hover:shadow-lg transition-shadow">
                {/* Avatar Preview */}
                <div className="relative bg-gray-900 h-48">
                  {avatar.photo_urls && avatar.photo_urls.length > 0 ? (
                    <img
                      src={avatar.photo_urls[0]}
                      alt={avatar.name}
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        // Fallback to user icon if image fails to load
                        e.currentTarget.style.display = 'none';
                        e.currentTarget.nextElementSibling?.classList.remove('hidden');
                      }}
                    />
                  ) : null}
                  <div className={`${avatar.photo_urls && avatar.photo_urls.length > 0 ? 'hidden' : ''} flex items-center justify-center h-full`}>
                    <User className="h-16 w-16 text-gray-600" />
                  </div>
                  
                  {avatar.is_active && (
                    <div className="absolute top-2 right-2 bg-green-500 text-white px-2 py-1 rounded-full text-xs flex items-center">
                      <CheckCircle className="h-3 w-3 mr-1" />
                      Active
                    </div>
                  )}
                </div>

                {/* Avatar Info */}
                <div className="p-4">
                  <h4 className="text-lg font-medium text-gray-900">{avatar.name}</h4>
                  {avatar.description && (
                    <p className="text-sm text-gray-500 mt-1 line-clamp-2">{avatar.description}</p>
                  )}

                  <div className="mt-3 flex items-center justify-between text-xs text-gray-500">
                    <div className="flex items-center space-x-3">
                      <span className="flex items-center">
                        <ImageIcon className="h-3 w-3 mr-1" />
                        {avatar.photo_urls.length} photos
                      </span>
                      <span className="flex items-center">
                        <Mic className="h-3 w-3 mr-1" />
                        {avatar.voice_sample_urls.length} voices
                      </span>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="mt-4 flex items-center space-x-2">
                    <button
                      onClick={() => setPreviewAvatar(avatar)}
                      className="flex-1 inline-flex items-center justify-center px-3 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
                    >
                      <Eye className="h-4 w-4 mr-1" />
                      Preview
                    </button>
                    <button
                      onClick={() => {
                        setEditingAvatar(avatar);
                        setShowCreateForm(true);
                      }}
                      className="p-2 text-gray-400 hover:text-gray-600 border border-gray-300 rounded-md"
                    >
                      <Edit className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(avatar.id)}
                      className="p-2 text-gray-400 hover:text-red-600 border border-gray-300 rounded-md"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-12">
            <Video className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No avatars yet</h3>
            <p className="mt-1 text-sm text-gray-500">
              Get started by creating your first AI avatar.
            </p>
            <button
              onClick={() => setShowCreateForm(true)}
              className="mt-4 inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700"
            >
              <Plus className="h-4 w-4 mr-2" />
              Create Avatar
            </button>
          </div>
        )}
      </div>

      {/* Preview Modal */}
      {previewAvatar && (
        <div className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6">
              <div className="flex justify-between items-center mb-6">
                <h3 className="text-xl font-semibold text-gray-900">Avatar Preview</h3>
                <button
                  onClick={() => setPreviewAvatar(null)}
                  className="text-gray-400 hover:text-gray-600 transition-colors"
                >
                  <X className="h-6 w-6" />
                </button>
              </div>

              <div className="space-y-6">
                {/* Interactive Customization Section */}
                <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-4">
                  <h5 className="text-sm font-semibold text-indigo-900 mb-3 flex items-center">
                    <Sparkles className="h-4 w-4 mr-2" />
                    Customize Preview
                  </h5>
                  <div className="grid grid-cols-2 gap-4">
                    {/* Photo Selector */}
                    <div>
                      <label className="block text-xs font-medium text-gray-700 mb-2">
                        Select Photo ({selectedPhotoIndex + 1}/{previewAvatar.photo_urls.length})
                      </label>
                      <div className="flex gap-2">
                        {previewAvatar.photo_urls.map((url, index) => (
                          <button
                            key={index}
                            onClick={() => setSelectedPhotoIndex(index)}
                            className={`relative w-16 h-16 rounded-lg overflow-hidden border-2 transition-all ${
                              selectedPhotoIndex === index
                                ? 'border-indigo-600 ring-2 ring-indigo-200'
                                : 'border-gray-300 hover:border-indigo-400'
                            }`}
                          >
                            <img
                              src={url}
                              alt={`Photo ${index + 1}`}
                              className="w-full h-full object-cover"
                              onError={(e) => {
                                e.currentTarget.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="100" height="100"%3E%3Crect fill="%23ddd" width="100" height="100"/%3E%3C/svg%3E';
                              }}
                            />
                            {selectedPhotoIndex === index && (
                              <div className="absolute inset-0 bg-indigo-600 bg-opacity-20 flex items-center justify-center">
                                <CheckCircle className="h-6 w-6 text-white" />
                              </div>
                            )}
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* Voice Selector */}
                    <div>
                      <label className="block text-xs font-medium text-gray-700 mb-2">
                        Select Voice ({selectedVoiceIndex + 1}/{previewAvatar.voice_sample_urls.length})
                      </label>
                      <div className="space-y-2">
                        {previewAvatar.voice_sample_urls.map((url, index) => (
                          <button
                            key={index}
                            onClick={() => setSelectedVoiceIndex(index)}
                            className={`w-full flex items-center justify-between px-3 py-2 rounded-lg border-2 transition-all ${
                              selectedVoiceIndex === index
                                ? 'border-indigo-600 bg-indigo-50'
                                : 'border-gray-300 hover:border-indigo-400 bg-white'
                            }`}
                          >
                            <div className="flex items-center">
                              <Volume2 className={`h-4 w-4 mr-2 ${
                                selectedVoiceIndex === index ? 'text-indigo-600' : 'text-gray-400'
                              }`} />
                              <span className={`text-sm ${
                                selectedVoiceIndex === index ? 'text-indigo-900 font-medium' : 'text-gray-700'
                              }`}>
                                Voice {index + 1}
                              </span>
                            </div>
                            {selectedVoiceIndex === index && (
                              <CheckCircle className="h-4 w-4 text-indigo-600" />
                            )}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                  <p className="text-xs text-indigo-700 mt-3 flex items-center">
                    <Sparkles className="h-3 w-3 mr-1" />
                    Select different photo and voice combinations to preview how your avatar will look and sound
                  </p>
                </div>

                {/* Video Preview */}
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <h5 className="text-sm font-medium text-gray-700 flex items-center">
                      <Play className="h-4 w-4 mr-2" />
                      AI Avatar Preview
                    </h5>
                    <span className="text-xs text-indigo-600 bg-indigo-50 px-2 py-1 rounded-full">
                      Photo {selectedPhotoIndex + 1} + Voice {selectedVoiceIndex + 1}
                    </span>
                  </div>
                  <div className="bg-gray-900 rounded-lg overflow-hidden shadow-xl">
                    {previewAvatar.preview_video_url ? (
                      <video
                        key={`${selectedPhotoIndex}-${selectedVoiceIndex}`}
                        src={previewAvatar.preview_video_url}
                        controls
                        autoPlay
                        className="w-full aspect-video"
                        poster={previewAvatar.photo_urls[selectedPhotoIndex]}
                      >
                        Your browser does not support the video tag.
                      </video>
                    ) : (
                      <div className="flex items-center justify-center h-96 bg-gradient-to-br from-gray-800 to-gray-900">
                        <div className="text-center">
                          <User className="h-24 w-24 text-gray-600 mx-auto mb-4" />
                          <p className="text-gray-400">No preview video available</p>
                          <p className="text-gray-500 text-sm mt-2">Generate avatar to create preview</p>
                        </div>
                      </div>
                    )}
                  </div>
                  <p className="text-xs text-gray-500 mt-2 flex items-center">
                    <Sparkles className="h-3 w-3 mr-1" />
                    This video shows the avatar with photorealistic lip-sync generated from selected photo and voice
                  </p>
                </div>

                {/* Avatar Info */}
                <div className="border-t pt-4">
                  <h4 className="text-lg font-semibold text-gray-900">{previewAvatar.name}</h4>
                  {previewAvatar.description && (
                    <p className="text-sm text-gray-600 mt-2">{previewAvatar.description}</p>
                  )}
                </div>

                {/* Metadata */}
                <div className="border-t pt-4 flex items-center justify-between text-xs text-gray-500">
                  <div className="flex items-center space-x-4">
                    <span>Created: {new Date(previewAvatar.created_at).toLocaleDateString()}</span>
                    <span>Updated: {new Date(previewAvatar.updated_at).toLocaleDateString()}</span>
                  </div>
                  {previewAvatar.is_active && (
                    <div className="flex items-center text-green-600">
                      <CheckCircle className="h-4 w-4 mr-1" />
                      <span className="font-medium">Active</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
