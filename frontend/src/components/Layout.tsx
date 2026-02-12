import { Outlet, Link, useLocation } from 'react-router-dom';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Home,
  Users,
  Building2,
  LogOut,
  Menu,
  X,
  Shield,
  Activity,
  Settings,
  CreditCard,
  HelpCircle,
  Video,
  BookOpen,
  GraduationCap,
  BarChart3,
} from 'lucide-react';
import { useAuthStore } from '../stores/authStore';
import NotificationBell from './NotificationBell';
import TenantBadge from './TenantBadge';
import RoleBadge from './RoleBadge';
import QuotaChip from './QuotaChip';
import { tenantApi } from '../services/api';

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, logout } = useAuthStore();
  const location = useLocation();

  // Fetch tenant data for context
  const { data: tenantData } = useQuery({
    queryKey: ['tenant', 'current'],
    queryFn: () => tenantApi.getCurrentTenant(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  // Mock quota data - replace with real API call
  const quotaData = {
    credits: { used: 245, total: 500 },
    aiCalls: { used: 742, total: 1000 },
    storage: { used: 62, total: 100 },
  };

  const mainNavigation = [
    { name: 'Dashboard', href: '/dashboard', icon: Home },
    { name: 'Avatar Studio', href: '/avatars', icon: Video },
    { name: 'Tutoring Sessions', href: '/sessions', icon: GraduationCap },
    ...(user?.role === 'admin' || user?.role === 'superadmin' ? [
      { name: 'AI Usage', href: '/ai-usage', icon: Activity },
      { name: 'Analytics', href: '/analytics', icon: BarChart3 },
      { name: 'Users', href: '/users', icon: Users },
      { name: 'Students', href: '/students', icon: BookOpen },
      { name: 'Account', href: '/tenant', icon: Building2 },
      { name: 'Super Admin', href: '/super-admin', icon: Shield },
    ] : []),
  ];

  const bottomNavigation = [
    { name: 'Settings', href: '/settings', icon: Settings },
    ...(user?.role === 'admin' || user?.role === 'superadmin' ? [
      { name: 'Billing', href: '/billing', icon: CreditCard },
    ] : []),
    { name: 'Help', href: '/help', icon: HelpCircle, external: true },
  ];

  const isActive = (href: string) => location.pathname === href || location.pathname.startsWith(href + '/');

  return (
    <div className="h-screen flex overflow-hidden bg-gray-50">
      {/* Mobile sidebar */}
      <div className={`fixed inset-0 flex z-40 md:hidden ${sidebarOpen ? '' : 'hidden'}`}>
        <div className="fixed inset-0 bg-black bg-opacity-50" onClick={() => setSidebarOpen(false)} />
        <div className="relative flex-1 flex flex-col max-w-xs w-full bg-white border-r border-gray-200">
          <div className="absolute top-0 right-0 -mr-12 pt-2">
            <button
              aria-label="Close sidebar"
              className="ml-1 flex items-center justify-center h-10 w-10 rounded-full focus:outline-none focus:ring-2 focus:ring-inset focus:ring-white"
              onClick={() => setSidebarOpen(false)}
            >
              <X className="h-6 w-6 text-white" aria-hidden="true" />
            </button>
          </div>
          <div className="flex-1 h-0 pt-5 pb-4 overflow-y-auto">
            <div className="flex-shrink-0 flex items-center px-4">
              <h1 className="text-xl font-bold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
                AITutor
              </h1>
            </div>
            <nav className="mt-5 px-2 space-y-1">
              {mainNavigation.map((item) => (
                <Link
                  key={item.name}
                  to={item.href}
                  className={`${isActive(item.href)
                    ? 'bg-gray-700 text-white'
                    : 'text-gray-300 hover:bg-gray-700 hover:text-white'
                    } group flex items-center px-2 py-2 text-base font-medium rounded-md transition-colors`}
                  onClick={() => setSidebarOpen(false)}
                >
                  <item.icon className="mr-4 h-6 w-6" />
                  {item.name}
                </Link>
              ))}
            </nav>
          </div>
        </div>
      </div>

      {/* Desktop sidebar */}
      <div className="hidden md:flex md:flex-shrink-0">
        <div className="flex flex-col w-64">
          <div className="flex flex-col h-0 flex-1 border-r border-gray-200 bg-white">
            <div className="flex-1 flex flex-col pt-5 pb-4 overflow-y-auto">
              <div className="flex items-center flex-shrink-0 px-4">
                <h1 className="text-xl font-bold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
                  AITutor
                </h1>
              </div>
              <nav className="mt-5 flex-1 px-2 space-y-1">
                {mainNavigation.map((item) => (
                  <Link
                    key={item.name}
                    to={item.href}
                    className={`${isActive(item.href)
                      ? 'bg-indigo-50 text-indigo-600 border-r-2 border-indigo-600'
                      : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                      } group flex items-center px-3 py-2 text-sm font-medium rounded-l-md transition-colors`}
                  >
                    <item.icon className="mr-3 h-5 w-5" />
                    {item.name}
                  </Link>
                ))}
              </nav>

              {/* Bottom Navigation */}
              <div className="mt-auto border-t border-gray-700 pt-4 px-2 space-y-1">
                {bottomNavigation.map((item) => (
                  <Link
                    key={item.name}
                    to={item.href}
                    target={item.external ? '_blank' : undefined}
                    className={`${isActive(item.href)
                      ? 'bg-indigo-50 text-indigo-600'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                      } group flex items-center px-3 py-2 text-sm font-medium rounded-md transition-colors`}
                  >
                    <item.icon className="mr-3 h-5 w-5" />
                    {item.name}
                  </Link>
                ))}
              </div>
            </div>

            {/* User Info */}
            <div className="flex-shrink-0 flex border-t border-gray-700 p-4">
              <div className="flex items-center w-full">
                <div className="flex-shrink-0">
                  <div className="h-9 w-9 rounded-full bg-gradient-to-r from-indigo-500 to-purple-500 flex items-center justify-center">
                    <span className="text-sm font-medium text-white">
                      {user?.email?.charAt(0).toUpperCase()}
                    </span>
                  </div>
                </div>
                <div className="ml-3 flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">{user?.full_name || user?.email}</p>
                  <p className="text-xs text-gray-600 capitalize">{user?.role?.replace('_', ' ')}</p>
                </div>
                <button
                  onClick={logout}
                  className="ml-2 flex-shrink-0 p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                  title="Sign out"
                >
                  <LogOut className="h-5 w-5" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div className="flex flex-col w-0 flex-1 overflow-hidden">
        {/* Top bar */}
        <div className="relative z-10 flex-shrink-0 flex h-14 bg-white border-b border-gray-200 shadow-sm">
          <button
            aria-label="Open sidebar"
            className="md:hidden px-4 text-gray-600 hover:text-gray-900 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-indigo-500"
            onClick={() => setSidebarOpen(true)}
          >
            <Menu className="h-6 w-6" aria-hidden="true" />
          </button>

          <div className="flex-1 flex items-center justify-end px-4 gap-3">
            {/* Tenant Context */}
            {tenantData && (
              <TenantBadge
                tenantName={tenantData.name}
                tenantId={tenantData.id}
                className="hidden md:flex"
              />
            )}
            
            {/* Role Badge */}
            {user?.role && (
              <RoleBadge role={user.role} className="hidden md:inline-flex" />
            )}
            
            {/* Quota Chip */}
            <QuotaChip
              used={quotaData.credits.used}
              total={quotaData.credits.total}
              label="Credits"
              className="hidden lg:inline-flex"
            />
            
            <NotificationBell />
          </div>
        </div>

        <main className="flex-1 relative z-0 overflow-y-auto focus:outline-none bg-gray-50">
          <div className="py-6">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
              <Outlet />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}