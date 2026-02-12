import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
    User,
    Lock,
    Bell,
    Shield,
    Trash2,
    Save,
    Loader2,
    CheckCircle,
    AlertCircle,
    Eye,
    EyeOff,
    Mail,
    Phone,
    Globe,
} from 'lucide-react';
import { useAuthStore } from '../stores/authStore';
import { api } from '../services/api';

// Profile Schema
const profileSchema = z.object({
    full_name: z.string().min(2, 'Name must be at least 2 characters'),
    email: z.string().email('Please enter a valid email'),
    phone: z.string().optional(),
    timezone: z.string().optional(),
});

// Password Schema
const passwordSchema = z.object({
    current_password: z.string().min(1, 'Current password is required'),
    new_password: z
        .string()
        .min(8, 'Password must be at least 8 characters')
        .regex(/[A-Z]/, 'Password must contain at least one uppercase letter')
        .regex(/[a-z]/, 'Password must contain at least one lowercase letter')
        .regex(/[0-9]/, 'Password must contain at least one number'),
    confirm_password: z.string(),
}).refine((data) => data.new_password === data.confirm_password, {
    message: "Passwords don't match",
    path: ['confirm_password'],
});

// Notification Schema
const notificationSchema = z.object({
    email_notifications: z.boolean(),
    usage_alerts: z.boolean(),
    billing_alerts: z.boolean(),
    product_updates: z.boolean(),
    security_alerts: z.boolean(),
});

type ProfileFormData = z.infer<typeof profileSchema>;
type PasswordFormData = z.infer<typeof passwordSchema>;
type NotificationFormData = z.infer<typeof notificationSchema>;

// Tab component
function Tab({
    active,
    onClick,
    icon: Icon,
    label
}: {
    active: boolean;
    onClick: () => void;
    icon: React.ElementType;
    label: string;
}) {
    return (
        <button
            onClick={onClick}
            className={`flex items-center gap-2 px-4 py-3 rounded-lg transition-colors ${active
                    ? 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/30'
                    : 'text-gray-400 hover:text-white hover:bg-gray-800'
                }`}
        >
            <Icon className="w-5 h-5" />
            <span className="font-medium">{label}</span>
        </button>
    );
}

// Success/Error Toast
function Toast({ type, message }: { type: 'success' | 'error'; message: string }) {
    return (
        <div
            className={`fixed bottom-4 right-4 flex items-center gap-2 px-4 py-3 rounded-lg shadow-lg z-50 ${type === 'success'
                    ? 'bg-emerald-500/20 border border-emerald-500/30 text-emerald-400'
                    : 'bg-red-500/20 border border-red-500/30 text-red-400'
                }`}
        >
            {type === 'success' ? (
                <CheckCircle className="w-5 h-5" />
            ) : (
                <AlertCircle className="w-5 h-5" />
            )}
            <span>{message}</span>
        </div>
    );
}

export default function AccountSettingsPage() {
    const { user } = useAuthStore();
    const queryClient = useQueryClient();
    const [activeTab, setActiveTab] = useState('profile');
    const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
    const [showCurrentPassword, setShowCurrentPassword] = useState(false);
    const [showNewPassword, setShowNewPassword] = useState(false);
    const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

    // Profile Form
    const profileForm = useForm<ProfileFormData>({
        resolver: zodResolver(profileSchema),
        defaultValues: {
            full_name: user?.full_name || '',
            email: user?.email || '',
            phone: '',
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        },
    });

    // Password Form
    const passwordForm = useForm<PasswordFormData>({
        resolver: zodResolver(passwordSchema),
    });

    // Notification Form
    const notificationForm = useForm<NotificationFormData>({
        resolver: zodResolver(notificationSchema),
        defaultValues: {
            email_notifications: true,
            usage_alerts: true,
            billing_alerts: true,
            product_updates: false,
            security_alerts: true,
        },
    });

    // Show toast helper
    const showToast = (type: 'success' | 'error', message: string) => {
        setToast({ type, message });
        setTimeout(() => setToast(null), 3000);
    };

    // Profile mutation
    const updateProfileMutation = useMutation({
        mutationFn: (data: ProfileFormData) => api.put('/users/me', data),
        onSuccess: () => {
            showToast('success', 'Profile updated successfully');
            queryClient.invalidateQueries({ queryKey: ['user'] });
        },
        onError: () => showToast('error', 'Failed to update profile'),
    });

    // Password mutation
    const changePasswordMutation = useMutation({
        mutationFn: (data: PasswordFormData) =>
            api.post('/auth/change-password', {
                current_password: data.current_password,
                new_password: data.new_password,
            }),
        onSuccess: () => {
            showToast('success', 'Password changed successfully');
            passwordForm.reset();
        },
        onError: () => showToast('error', 'Failed to change password. Check your current password.'),
    });

    // Notification mutation
    const updateNotificationsMutation = useMutation({
        mutationFn: (data: NotificationFormData) => api.put('/users/me/notifications', data),
        onSuccess: () => showToast('success', 'Notification preferences updated'),
        onError: () => showToast('error', 'Failed to update preferences'),
    });

    // Delete account mutation
    const deleteAccountMutation = useMutation({
        mutationFn: () => api.delete('/users/me'),
        onSuccess: () => {
            useAuthStore.getState().logout();
            window.location.href = '/login';
        },
        onError: () => showToast('error', 'Failed to delete account'),
    });

    return (
        <div className="min-h-screen bg-gray-900 p-6">
            <div className="max-w-4xl mx-auto">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-2xl font-bold text-white">Account Settings</h1>
                    <p className="text-gray-400">Manage your account settings and preferences</p>
                </div>

                {/* Tabs */}
                <div className="flex flex-wrap gap-2 mb-6">
                    <Tab
                        active={activeTab === 'profile'}
                        onClick={() => setActiveTab('profile')}
                        icon={User}
                        label="Profile"
                    />
                    <Tab
                        active={activeTab === 'password'}
                        onClick={() => setActiveTab('password')}
                        icon={Lock}
                        label="Password"
                    />
                    <Tab
                        active={activeTab === 'notifications'}
                        onClick={() => setActiveTab('notifications')}
                        icon={Bell}
                        label="Notifications"
                    />
                    <Tab
                        active={activeTab === 'security'}
                        onClick={() => setActiveTab('security')}
                        icon={Shield}
                        label="Security"
                    />
                </div>

                {/* Content */}
                <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6">
                    {/* Profile Tab */}
                    {activeTab === 'profile' && (
                        <form onSubmit={profileForm.handleSubmit((data) => updateProfileMutation.mutate(data))}>
                            <h2 className="text-lg font-semibold text-white mb-4">Profile Information</h2>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">Full Name</label>
                                    <div className="relative">
                                        <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <input
                                            {...profileForm.register('full_name')}
                                            className="w-full pl-10 pr-4 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-indigo-500"
                                        />
                                    </div>
                                    {profileForm.formState.errors.full_name && (
                                        <p className="mt-1 text-sm text-red-400">{profileForm.formState.errors.full_name.message}</p>
                                    )}
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">Email</label>
                                    <div className="relative">
                                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <input
                                            {...profileForm.register('email')}
                                            type="email"
                                            className="w-full pl-10 pr-4 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-indigo-500"
                                        />
                                    </div>
                                    {profileForm.formState.errors.email && (
                                        <p className="mt-1 text-sm text-red-400">{profileForm.formState.errors.email.message}</p>
                                    )}
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">Phone (optional)</label>
                                    <div className="relative">
                                        <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <input
                                            {...profileForm.register('phone')}
                                            type="tel"
                                            placeholder="+1 (555) 000-0000"
                                            className="w-full pl-10 pr-4 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">Timezone</label>
                                    <div className="relative">
                                        <Globe className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <select
                                            {...profileForm.register('timezone')}
                                            className="w-full pl-10 pr-4 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-indigo-500"
                                        >
                                            <option value="America/New_York">Eastern Time (ET)</option>
                                            <option value="America/Chicago">Central Time (CT)</option>
                                            <option value="America/Denver">Mountain Time (MT)</option>
                                            <option value="America/Los_Angeles">Pacific Time (PT)</option>
                                            <option value="Europe/London">London (GMT)</option>
                                            <option value="Europe/Paris">Paris (CET)</option>
                                            <option value="Asia/Tokyo">Tokyo (JST)</option>
                                            <option value="Asia/Singapore">Singapore (SGT)</option>
                                        </select>
                                    </div>
                                </div>
                            </div>

                            <div className="mt-6 flex justify-end">
                                <button
                                    type="submit"
                                    disabled={updateProfileMutation.isPending}
                                    className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-600 text-white rounded-lg transition-colors"
                                >
                                    {updateProfileMutation.isPending ? (
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                    ) : (
                                        <Save className="w-4 h-4" />
                                    )}
                                    Save Changes
                                </button>
                            </div>
                        </form>
                    )}

                    {/* Password Tab */}
                    {activeTab === 'password' && (
                        <form onSubmit={passwordForm.handleSubmit((data) => changePasswordMutation.mutate(data))}>
                            <h2 className="text-lg font-semibold text-white mb-4">Change Password</h2>
                            <div className="space-y-4 max-w-md">
                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">Current Password</label>
                                    <div className="relative">
                                        <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <input
                                            {...passwordForm.register('current_password')}
                                            type={showCurrentPassword ? 'text' : 'password'}
                                            className="w-full pl-10 pr-12 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-indigo-500"
                                        />
                                        <button
                                            type="button"
                                            onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                                            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
                                        >
                                            {showCurrentPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                                        </button>
                                    </div>
                                    {passwordForm.formState.errors.current_password && (
                                        <p className="mt-1 text-sm text-red-400">{passwordForm.formState.errors.current_password.message}</p>
                                    )}
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">New Password</label>
                                    <div className="relative">
                                        <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <input
                                            {...passwordForm.register('new_password')}
                                            type={showNewPassword ? 'text' : 'password'}
                                            className="w-full pl-10 pr-12 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-indigo-500"
                                        />
                                        <button
                                            type="button"
                                            onClick={() => setShowNewPassword(!showNewPassword)}
                                            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
                                        >
                                            {showNewPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                                        </button>
                                    </div>
                                    {passwordForm.formState.errors.new_password && (
                                        <p className="mt-1 text-sm text-red-400">{passwordForm.formState.errors.new_password.message}</p>
                                    )}
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-gray-300 mb-1">Confirm New Password</label>
                                    <div className="relative">
                                        <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                        <input
                                            {...passwordForm.register('confirm_password')}
                                            type="password"
                                            className="w-full pl-10 pr-4 py-2.5 bg-gray-900/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-indigo-500"
                                        />
                                    </div>
                                    {passwordForm.formState.errors.confirm_password && (
                                        <p className="mt-1 text-sm text-red-400">{passwordForm.formState.errors.confirm_password.message}</p>
                                    )}
                                </div>
                            </div>

                            <div className="mt-6 flex justify-end">
                                <button
                                    type="submit"
                                    disabled={changePasswordMutation.isPending}
                                    className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-600 text-white rounded-lg transition-colors"
                                >
                                    {changePasswordMutation.isPending ? (
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                    ) : (
                                        <Lock className="w-4 h-4" />
                                    )}
                                    Change Password
                                </button>
                            </div>
                        </form>
                    )}

                    {/* Notifications Tab */}
                    {activeTab === 'notifications' && (
                        <form onSubmit={notificationForm.handleSubmit((data) => updateNotificationsMutation.mutate(data))}>
                            <h2 className="text-lg font-semibold text-white mb-4">Notification Preferences</h2>
                            <div className="space-y-4">
                                {[
                                    { key: 'email_notifications', label: 'Email Notifications', desc: 'Receive email updates about your account' },
                                    { key: 'usage_alerts', label: 'Usage Alerts', desc: 'Get notified when approaching usage limits' },
                                    { key: 'billing_alerts', label: 'Billing Alerts', desc: 'Receive billing and payment notifications' },
                                    { key: 'product_updates', label: 'Product Updates', desc: 'Learn about new features and improvements' },
                                    { key: 'security_alerts', label: 'Security Alerts', desc: 'Get notified about security events' },
                                ].map(({ key, label, desc }) => (
                                    <label
                                        key={key}
                                        className="flex items-center justify-between p-4 bg-gray-900/50 rounded-lg cursor-pointer hover:bg-gray-900/70 transition-colors"
                                    >
                                        <div>
                                            <p className="text-white font-medium">{label}</p>
                                            <p className="text-sm text-gray-400">{desc}</p>
                                        </div>
                                        <input
                                            type="checkbox"
                                            {...notificationForm.register(key as keyof NotificationFormData)}
                                            className="w-5 h-5 rounded bg-gray-700 border-gray-600 text-indigo-600 focus:ring-indigo-500"
                                        />
                                    </label>
                                ))}
                            </div>

                            <div className="mt-6 flex justify-end">
                                <button
                                    type="submit"
                                    disabled={updateNotificationsMutation.isPending}
                                    className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-600 text-white rounded-lg transition-colors"
                                >
                                    {updateNotificationsMutation.isPending ? (
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                    ) : (
                                        <Save className="w-4 h-4" />
                                    )}
                                    Save Preferences
                                </button>
                            </div>
                        </form>
                    )}

                    {/* Security Tab */}
                    {activeTab === 'security' && (
                        <div>
                            <h2 className="text-lg font-semibold text-white mb-4">Security Settings</h2>

                            {/* Active Sessions */}
                            <div className="mb-8">
                                <h3 className="text-md font-medium text-gray-300 mb-3">Active Sessions</h3>
                                <div className="space-y-2">
                                    <div className="flex items-center justify-between p-4 bg-gray-900/50 rounded-lg">
                                        <div>
                                            <p className="text-white">Current Session</p>
                                            <p className="text-sm text-gray-400">Last active: Just now</p>
                                        </div>
                                        <span className="text-xs bg-emerald-500/20 text-emerald-400 px-2 py-1 rounded">Active</span>
                                    </div>
                                </div>
                            </div>

                            {/* Two-Factor Authentication */}
                            <div className="mb-8">
                                <h3 className="text-md font-medium text-gray-300 mb-3">Two-Factor Authentication</h3>
                                <div className="p-4 bg-gray-900/50 rounded-lg">
                                    <div className="flex items-center justify-between">
                                        <div>
                                            <p className="text-white">2FA Status</p>
                                            <p className="text-sm text-gray-400">Add an extra layer of security to your account</p>
                                        </div>
                                        <button className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg transition-colors">
                                            Enable 2FA
                                        </button>
                                    </div>
                                </div>
                            </div>

                            {/* Danger Zone */}
                            <div>
                                <h3 className="text-md font-medium text-red-400 mb-3">Danger Zone</h3>
                                <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg">
                                    <div className="flex items-center justify-between">
                                        <div>
                                            <p className="text-white">Delete Account</p>
                                            <p className="text-sm text-gray-400">Permanently delete your account and all data</p>
                                        </div>
                                        <button
                                            onClick={() => setShowDeleteConfirm(true)}
                                            className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-500 text-white rounded-lg transition-colors"
                                        >
                                            <Trash2 className="w-4 h-4" />
                                            Delete Account
                                        </button>
                                    </div>
                                </div>
                            </div>

                            {/* Delete Confirmation Modal */}
                            {showDeleteConfirm && (
                                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
                                    <div className="bg-gray-800 border border-gray-700 rounded-xl p-6 max-w-md w-full mx-4">
                                        <h3 className="text-xl font-semibold text-white mb-2">Delete Account?</h3>
                                        <p className="text-gray-400 mb-6">
                                            This action cannot be undone. All your data, including courses and usage history, will be permanently deleted.
                                        </p>
                                        <div className="flex gap-3">
                                            <button
                                                onClick={() => setShowDeleteConfirm(false)}
                                                className="flex-1 px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors"
                                            >
                                                Cancel
                                            </button>
                                            <button
                                                onClick={() => deleteAccountMutation.mutate()}
                                                disabled={deleteAccountMutation.isPending}
                                                className="flex-1 flex items-center justify-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-500 text-white rounded-lg transition-colors"
                                            >
                                                {deleteAccountMutation.isPending ? (
                                                    <Loader2 className="w-4 h-4 animate-spin" />
                                                ) : (
                                                    'Delete Forever'
                                                )}
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>

            {/* Toast */}
            {toast && <Toast type={toast.type} message={toast.message} />}
        </div>
    );
}
