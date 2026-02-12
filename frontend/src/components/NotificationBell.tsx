import { useState, useRef, useEffect } from 'react';
import { Bell, X, Check, CheckCheck, Trash2, AlertTriangle, AlertCircle, Info, CheckCircle } from 'lucide-react';
import { useNotificationStore, type Notification, requestNotificationPermission } from '../stores/notificationStore';

// Simple relative time formatting (no external dependency)
function formatTime(timestamp: number): string {
    const now = Date.now();
    const diffMs = now - timestamp;
    const diffSec = Math.floor(diffMs / 1000);
    const diffMin = Math.floor(diffSec / 60);
    const diffHour = Math.floor(diffMin / 60);
    const diffDay = Math.floor(diffHour / 24);

    if (diffSec < 60) return 'just now';
    if (diffMin < 60) return `${diffMin} minute${diffMin !== 1 ? 's' : ''} ago`;
    if (diffHour < 24) return `${diffHour} hour${diffHour !== 1 ? 's' : ''} ago`;
    if (diffDay < 7) return `${diffDay} day${diffDay !== 1 ? 's' : ''} ago`;

    return new Date(timestamp).toLocaleDateString();
}

// Get icon for notification type
function getNotificationIcon(type: Notification['type']) {
    switch (type) {
        case 'error':
            return <AlertCircle className="w-5 h-5 text-red-400" />;
        case 'warning':
            return <AlertTriangle className="w-5 h-5 text-amber-400" />;
        case 'success':
            return <CheckCircle className="w-5 h-5 text-emerald-400" />;
        default:
            return <Info className="w-5 h-5 text-blue-400" />;
    }
}

// Get background color for notification type
function getNotificationBg(type: Notification['type'], read: boolean) {
    if (read) return 'bg-gray-800/50';

    switch (type) {
        case 'error':
            return 'bg-red-500/10 border-l-2 border-l-red-500';
        case 'warning':
            return 'bg-amber-500/10 border-l-2 border-l-amber-500';
        case 'success':
            return 'bg-emerald-500/10 border-l-2 border-l-emerald-500';
        default:
            return 'bg-blue-500/10 border-l-2 border-l-blue-500';
    }
}

interface NotificationItemProps {
    notification: Notification;
    onMarkRead: (id: string) => void;
    onRemove: (id: string) => void;
}

function NotificationItem({ notification, onMarkRead, onRemove }: NotificationItemProps) {
    return (
        <div
            className={`p-3 rounded-lg ${getNotificationBg(notification.type, notification.read)} transition-colors hover:bg-gray-700/50`}
        >
            <div className="flex items-start gap-3">
                <div className="flex-shrink-0 mt-0.5">
                    {getNotificationIcon(notification.type)}
                </div>
                <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                        <p className={`text-sm font-medium ${notification.read ? 'text-gray-400' : 'text-gray-200'}`}>
                            {notification.title}
                        </p>
                        <span className="text-xs text-gray-500 whitespace-nowrap">
                            {formatTime(notification.timestamp)}
                        </span>
                    </div>
                    <p className={`text-sm mt-0.5 ${notification.read ? 'text-gray-500' : 'text-gray-400'}`}>
                        {notification.message}
                    </p>
                    {notification.source && (
                        <span className="inline-block mt-1 text-xs px-2 py-0.5 rounded bg-gray-700 text-gray-400">
                            {notification.source.replace('_', ' ')}
                        </span>
                    )}
                </div>
                <div className="flex-shrink-0 flex items-center gap-1">
                    {!notification.read && (
                        <button
                            onClick={() => onMarkRead(notification.id)}
                            className="p-1 text-gray-500 hover:text-gray-300 hover:bg-gray-700 rounded"
                            title="Mark as read"
                        >
                            <Check className="w-4 h-4" />
                        </button>
                    )}
                    <button
                        onClick={() => onRemove(notification.id)}
                        className="p-1 text-gray-500 hover:text-red-400 hover:bg-gray-700 rounded"
                        title="Remove"
                    >
                        <X className="w-4 h-4" />
                    </button>
                </div>
            </div>
        </div>
    );
}

export default function NotificationBell() {
    const [isOpen, setIsOpen] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    const {
        notifications,
        unreadCount,
        markAsRead,
        markAllAsRead,
        removeNotification,
        clearAllNotifications,
    } = useNotificationStore();

    // Close dropdown when clicking outside
    useEffect(() => {
        function handleClickOutside(event: MouseEvent) {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
                setIsOpen(false);
            }
        }

        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    // Request notification permission when dropdown is first opened
    const handleOpen = async () => {
        setIsOpen(!isOpen);
        if (!isOpen) {
            await requestNotificationPermission();
        }
    };

    return (
        <div className="relative" ref={dropdownRef}>
            {/* Bell Button */}
            <button
                onClick={handleOpen}
                className="relative p-2 text-gray-400 hover:text-gray-200 hover:bg-gray-700 rounded-full transition-colors"
                aria-label={`Notifications ${unreadCount > 0 ? `(${unreadCount} unread)` : ''}`}
            >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 flex items-center justify-center min-w-[18px] h-[18px] px-1 text-xs font-medium text-white bg-red-500 rounded-full">
                        {unreadCount > 99 ? '99+' : unreadCount}
                    </span>
                )}
            </button>

            {/* Dropdown */}
            {isOpen && (
                <div className="absolute right-0 mt-2 w-96 bg-gray-800 border border-gray-700 rounded-xl shadow-xl z-50 overflow-hidden">
                    {/* Header */}
                    <div className="flex items-center justify-between px-4 py-3 border-b border-gray-700 bg-gray-900/50">
                        <h3 className="text-sm font-semibold text-white">Notifications</h3>
                        <div className="flex items-center gap-2">
                            {unreadCount > 0 && (
                                <button
                                    onClick={markAllAsRead}
                                    className="flex items-center gap-1 px-2 py-1 text-xs text-gray-400 hover:text-gray-200 hover:bg-gray-700 rounded transition-colors"
                                    title="Mark all as read"
                                >
                                    <CheckCheck className="w-4 h-4" />
                                    Mark all read
                                </button>
                            )}
                            {notifications.length > 0 && (
                                <button
                                    onClick={clearAllNotifications}
                                    className="flex items-center gap-1 px-2 py-1 text-xs text-gray-400 hover:text-red-400 hover:bg-gray-700 rounded transition-colors"
                                    title="Clear all"
                                >
                                    <Trash2 className="w-4 h-4" />
                                </button>
                            )}
                        </div>
                    </div>

                    {/* Notification List */}
                    <div className="max-h-96 overflow-y-auto">
                        {notifications.length === 0 ? (
                            <div className="flex flex-col items-center justify-center py-8 text-gray-500">
                                <Bell className="w-12 h-12 mb-2 opacity-50" />
                                <p className="text-sm">No notifications</p>
                            </div>
                        ) : (
                            <div className="p-2 space-y-2">
                                {notifications.map((notification) => (
                                    <NotificationItem
                                        key={notification.id}
                                        notification={notification}
                                        onMarkRead={markAsRead}
                                        onRemove={removeNotification}
                                    />
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Footer */}
                    {notifications.length > 0 && (
                        <div className="px-4 py-2 border-t border-gray-700 bg-gray-900/50">
                            <p className="text-xs text-gray-500 text-center">
                                Showing {notifications.length} notification{notifications.length !== 1 ? 's' : ''}
                            </p>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
