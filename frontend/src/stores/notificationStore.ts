import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export type NotificationType = 'info' | 'warning' | 'error' | 'success';

export interface Notification {
    id: string;
    type: NotificationType;
    title: string;
    message: string;
    timestamp: number;
    read: boolean;
    source?: 'cost_alert' | 'service_health' | 'rate_limit' | 'system';
    data?: Record<string, unknown>;
}

export interface CostAlertSettings {
    enabled: boolean;
    threshold: number; // Percentage (0-100)
    emailEnabled: boolean;
    inAppEnabled: boolean;
}

interface NotificationStore {
    // Notifications
    notifications: Notification[];
    unreadCount: number;

    // Cost Alert Settings
    costAlertSettings: CostAlertSettings;

    // Actions
    addNotification: (notification: Omit<Notification, 'id' | 'timestamp' | 'read'>) => void;
    markAsRead: (id: string) => void;
    markAllAsRead: () => void;
    removeNotification: (id: string) => void;
    clearAllNotifications: () => void;

    // Cost Alert Actions
    updateCostAlertSettings: (settings: Partial<CostAlertSettings>) => void;
    checkCostThreshold: (currentCost: number, budget: number) => void;

    // Service Health Alerts
    addServiceHealthAlert: (service: string, status: string, message?: string) => void;

    // Rate Limit Alerts
    addRateLimitAlert: (metric: string, current: number, limit: number) => void;
}

export const useNotificationStore = create<NotificationStore>()(
    persist(
        (set, get) => ({
            // Initial state
            notifications: [],
            unreadCount: 0,

            costAlertSettings: {
                enabled: true,
                threshold: 80,
                emailEnabled: false,
                inAppEnabled: true,
            },

            // Add a new notification
            addNotification: (notification) => {
                const id = `notif-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
                const newNotification: Notification = {
                    ...notification,
                    id,
                    timestamp: Date.now(),
                    read: false,
                };

                set((state) => ({
                    notifications: [newNotification, ...state.notifications].slice(0, 50), // Keep last 50
                    unreadCount: state.unreadCount + 1,
                }));

                // Show browser notification if enabled
                if (Notification.permission === 'granted' && notification.type !== 'info') {
                    new Notification(notification.title, {
                        body: notification.message,
                        icon: '/favicon.ico',
                    });
                }
            },

            // Mark a notification as read
            markAsRead: (id) => {
                set((state) => {
                    const notifications = state.notifications.map((n) =>
                        n.id === id ? { ...n, read: true } : n
                    );
                    const unreadCount = notifications.filter((n) => !n.read).length;
                    return { notifications, unreadCount };
                });
            },

            // Mark all notifications as read
            markAllAsRead: () => {
                set((state) => ({
                    notifications: state.notifications.map((n) => ({ ...n, read: true })),
                    unreadCount: 0,
                }));
            },

            // Remove a notification
            removeNotification: (id) => {
                set((state) => {
                    const notification = state.notifications.find((n) => n.id === id);
                    return {
                        notifications: state.notifications.filter((n) => n.id !== id),
                        unreadCount: notification && !notification.read
                            ? state.unreadCount - 1
                            : state.unreadCount,
                    };
                });
            },

            // Clear all notifications
            clearAllNotifications: () => {
                set({ notifications: [], unreadCount: 0 });
            },

            // Update cost alert settings
            updateCostAlertSettings: (settings) => {
                set((state) => ({
                    costAlertSettings: { ...state.costAlertSettings, ...settings },
                }));
            },

            // Check if cost threshold is exceeded and trigger alert
            checkCostThreshold: (currentCost: number, budget: number) => {
                const { costAlertSettings, notifications, addNotification } = get();

                if (!costAlertSettings.enabled || !costAlertSettings.inAppEnabled) {
                    return;
                }

                const utilizationPercent = (currentCost / budget) * 100;

                // Check if we've already alerted for this threshold
                const existingAlert = notifications.find(
                    (n) =>
                        n.source === 'cost_alert' &&
                        n.data?.threshold === costAlertSettings.threshold &&
                        Date.now() - n.timestamp < 24 * 60 * 60 * 1000 // Within last 24 hours
                );

                if (existingAlert) {
                    return; // Already alerted
                }

                if (utilizationPercent >= costAlertSettings.threshold) {
                    addNotification({
                        type: utilizationPercent >= 95 ? 'error' : 'warning',
                        title: 'AI Usage Budget Alert',
                        message: `Your AI usage has reached ${utilizationPercent.toFixed(1)}% of your monthly budget ($${currentCost.toFixed(2)} / $${budget.toFixed(2)})`,
                        source: 'cost_alert',
                        data: {
                            currentCost,
                            budget,
                            threshold: costAlertSettings.threshold,
                            utilizationPercent,
                        },
                    });
                }
            },

            // Add service health alert
            addServiceHealthAlert: (service: string, status: string, message?: string) => {
                const { addNotification, notifications } = get();

                // Don't duplicate alerts within 5 minutes
                const recentAlert = notifications.find(
                    (n) =>
                        n.source === 'service_health' &&
                        n.data?.service === service &&
                        Date.now() - n.timestamp < 5 * 60 * 1000
                );

                if (recentAlert) {
                    return;
                }

                const isDown = status === 'down';
                const isDegraded = status === 'degraded';

                addNotification({
                    type: isDown ? 'error' : isDegraded ? 'warning' : 'info',
                    title: `${service.charAt(0).toUpperCase() + service.slice(1)} Service ${isDown ? 'Down' : isDegraded ? 'Degraded' : 'Recovered'}`,
                    message: message || `The ${service} AI service is ${status}. ${isDown ? 'Fallback may be active.' : ''}`,
                    source: 'service_health',
                    data: { service, status },
                });
            },

            // Add rate limit alert
            addRateLimitAlert: (metric: string, current: number, limit: number) => {
                const { addNotification, notifications } = get();

                // Don't duplicate alerts within 1 hour
                const recentAlert = notifications.find(
                    (n) =>
                        n.source === 'rate_limit' &&
                        n.data?.metric === metric &&
                        Date.now() - n.timestamp < 60 * 60 * 1000
                );

                if (recentAlert) {
                    return;
                }

                const utilizationPercent = (current / limit) * 100;

                if (utilizationPercent >= 90) {
                    addNotification({
                        type: utilizationPercent >= 100 ? 'error' : 'warning',
                        title: 'Rate Limit Warning',
                        message: `You're at ${utilizationPercent.toFixed(0)}% of your ${metric} limit (${current.toLocaleString()} / ${limit.toLocaleString()})`,
                        source: 'rate_limit',
                        data: { metric, current, limit, utilizationPercent },
                    });
                }
            },
        }),
        {
            name: 'notification-storage',
            partialize: (state) => ({
                costAlertSettings: state.costAlertSettings,
                // Don't persist notifications - they should be fresh each session
            }),
        }
    )
);

// Request notification permission on load
if (typeof window !== 'undefined' && 'Notification' in window) {
    if (Notification.permission === 'default') {
        // We'll request permission when the user interacts with the app
        // Don't auto-request to avoid annoying users
    }
}

// Export a function to request notification permission
export const requestNotificationPermission = async (): Promise<boolean> => {
    if (!('Notification' in window)) {
        return false;
    }

    if (Notification.permission === 'granted') {
        return true;
    }

    if (Notification.permission === 'denied') {
        return false;
    }

    const permission = await Notification.requestPermission();
    return permission === 'granted';
};
