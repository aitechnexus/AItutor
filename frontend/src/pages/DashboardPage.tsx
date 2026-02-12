import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Users,
  BookOpen,
  MessageSquare,
  TrendingUp,
  Activity,
  Clock,
  Sparkles,
  ArrowRight,
  Zap,
  Settings,
  CreditCard,
  AlertCircle,
  GraduationCap,
  Video,
} from 'lucide-react';
import { tenantApi, userApi } from '../services/api';
import { useAuthStore } from '../stores/authStore';
import LoadingSkeleton from '../components/LoadingSkeleton';

interface TenantStats {
  total_users: number;
  total_courses: number;
  total_sessions: number;
  active_users: number;
}

interface Tenant {
  id: string;
  name: string;
  domain: string;
  subscription_plan: string;
  stats?: TenantStats;
}

interface UserWithStats {
  id: string;
  email: string;
  role: string;
  stats?: Record<string, unknown>;
}

// Quick Action Card Component
function QuickActionCard({
  title,
  description,
  icon: Icon,
  href,
  color,
}: {
  title: string;
  description: string;
  icon: React.ElementType;
  href: string;
  color: string;
}) {
  return (
    <Link
      to={href}
      className="group flex items-center gap-4 p-4 bg-white border border-gray-200 rounded-xl hover:border-gray-300 hover:bg-gray-50 transition-all shadow-sm"
    >
      <div className={`w-12 h-12 rounded-lg flex items-center justify-center ${color}`}>
        <Icon className="w-6 h-6 text-white" />
      </div>
      <div className="flex-1">
        <h3 className="text-white font-medium group-hover:text-indigo-400 transition-colors">
          {title}
        </h3>
        <p className="text-sm text-gray-400">{description}</p>
      </div>
      <ArrowRight className="w-5 h-5 text-gray-500 group-hover:text-indigo-400 group-hover:translate-x-1 transition-all" />
    </Link>
  );
}

// Stat Card Component
function StatCard({
  name,
  value,
  icon: Icon,
  change,
  changeType,
}: {
  name: string;
  value: number | string;
  icon: React.ElementType;
  change: string;
  changeType: 'positive' | 'negative';
}) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 hover:border-gray-300 transition-colors shadow-sm">
      <div className="flex items-center justify-between">
        <div className="w-10 h-10 bg-indigo-500/20 rounded-lg flex items-center justify-center">
          <Icon className="w-5 h-5 text-indigo-400" />
        </div>
        <div className={`flex items-center gap-1 text-sm font-medium ${changeType === 'positive' ? 'text-emerald-400' : 'text-red-400'
          }`}>
          <TrendingUp className={`w-4 h-4 ${changeType === 'negative' ? 'rotate-180' : ''}`} />
          {change}
        </div>
      </div>
      <div className="mt-4">
        <p className="text-2xl font-bold text-white">{value}</p>
        <p className="text-sm text-gray-400">{name}</p>
      </div>
    </div>
  );
}

// Activity Item Component
function ActivityItem({
  icon: Icon,
  color,
  title,
  time,
}: {
  icon: React.ElementType;
  color: string;
  title: React.ReactNode;
  time: string;
}) {
  return (
    <div className="flex items-start gap-4 p-4 hover:bg-gray-50 rounded-lg transition-colors">
      <div className={`w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 ${color}`}>
        <Icon className="w-5 h-5 text-white" />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-gray-300">{title}</p>
        <p className="text-xs text-gray-500 flex items-center gap-1 mt-1">
          <Clock className="w-3 h-3" />
          {time}
        </p>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuthStore();

  const { data: tenantData, isLoading: tenantLoading, error: tenantError } = useQuery<Tenant>({
    queryKey: ['tenant', 'current'],
    queryFn: () => tenantApi.getCurrentTenant(),
    retry: 2,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const { data: userData, isLoading: userLoading } = useQuery<UserWithStats>({
    queryKey: ['user', 'current'],
    queryFn: () => userApi.getCurrentUser(),
    retry: 2,
    staleTime: 5 * 60 * 1000,
  });

  // Show loading state
  if (tenantLoading || userLoading) {
    return (
      <div className="space-y-8">
        <LoadingSkeleton className="h-32 w-full" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <LoadingSkeleton key={i} className="h-32" />
          ))}
        </div>
      </div>
    );
  }

  // Show error state
  if (tenantError) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-white mb-2">Failed to load dashboard</h3>
          <p className="text-gray-400 mb-4">Please try refreshing the page</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg transition-colors"
          >
            Refresh Page
          </button>
        </div>
      </div>
    );
  }

  const stats = [
    {
      name: 'Total Users',
      value: tenantData?.stats?.total_users || 0,
      icon: Users,
      change: '+12%',
      changeType: 'positive' as const,
    },
    {
      name: 'Active Courses',
      value: tenantData?.stats?.total_courses || 0,
      icon: BookOpen,
      change: '+8%',
      changeType: 'positive' as const,
    },
    {
      name: 'Tutoring Sessions',
      value: tenantData?.stats?.total_sessions || 0,
      icon: MessageSquare,
      change: '+23%',
      changeType: 'positive' as const,
    },
    {
      name: 'Active Users',
      value: tenantData?.stats?.active_users || 0,
      icon: Activity,
      change: '+5%',
      changeType: 'positive' as const,
    },
  ];

  // Quick actions based on user role
  const isAdmin = user?.role === 'admin' || user?.role === 'superadmin';
  
  const quickActions = [
    ...(isAdmin ? [{
      title: 'Create AI Course',
      description: 'Generate a new course with AI',
      icon: Sparkles,
      href: '/courses/new',
      color: 'bg-gradient-to-r from-indigo-500 to-purple-500',
    }] : []),
    {
      title: 'Start Tutoring',
      description: 'Begin an AI tutoring session',
      icon: GraduationCap,
      href: '/sessions',
      color: 'bg-gradient-to-r from-indigo-500 to-purple-500',
    },
    {
      title: 'Avatar Studio',
      description: 'Create and manage AI avatars',
      icon: Video,
      href: '/avatars',
      color: 'bg-gradient-to-r from-emerald-500 to-teal-500',
    },
    ...(isAdmin ? [{
      title: 'View AI Usage',
      description: 'Monitor your AI consumption',
      icon: Activity,
      href: '/ai-usage',
      color: 'bg-gradient-to-r from-blue-500 to-cyan-500',
    }] : []),
    ...(isAdmin ? [{
      title: 'Manage Billing',
      description: 'View plans and invoices',
      icon: CreditCard,
      href: '/billing',
      color: 'bg-gradient-to-r from-amber-500 to-orange-500',
    }] : []),
    {
      title: 'Account Settings',
      description: 'Update your preferences',
      icon: Settings,
      href: '/settings',
      color: 'bg-gradient-to-r from-pink-500 to-rose-500',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Welcome Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Welcome back, {user?.full_name || user?.email?.split('@')[0]}! 👋
          </h1>
          <p className="mt-1 text-gray-400">
            {isAdmin 
              ? "Here's what's happening with your AI tutoring platform today."
              : "Ready to start learning? Choose a tutoring session to begin."}
          </p>
        </div>
        {isAdmin ? (
          <Link
            to="/courses/new"
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-medium rounded-lg transition-all shadow-lg shadow-indigo-500/25"
          >
            <Zap className="w-5 h-5" />
            Create Course
          </Link>
        ) : (
          <Link
            to="/sessions"
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-medium rounded-lg transition-all shadow-lg shadow-indigo-500/25"
          >
            <GraduationCap className="w-5 h-5" />
            Start Learning
          </Link>
        )}
      </div>

      {/* Tenant Info Card */}
      {tenantData && (
        <div className="bg-gradient-to-r from-indigo-900/50 to-purple-900/50 border border-indigo-700/50 rounded-xl p-6">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 bg-gradient-to-r from-indigo-500 to-purple-500 rounded-xl flex items-center justify-center">
              <span className="text-xl font-bold text-white">
                {tenantData.name.charAt(0)}
              </span>
            </div>
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-white">
                {tenantData.name}
              </h3>
              <p className="text-sm text-indigo-300">
                {tenantData.domain} • <span className="capitalize">{tenantData.subscription_plan} Plan</span>
              </p>
            </div>
            <Link
              to="/tenant"
              className="px-4 py-2 bg-white/10 hover:bg-white/20 text-white text-sm font-medium rounded-lg transition-colors"
            >
              Manage
            </Link>
          </div>
        </div>
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <StatCard key={stat.name} {...stat} />
        ))}
      </div>

      {/* Quick Actions */}
      <div>
        <h2 className="text-lg font-semibold text-white mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {quickActions.map((action) => (
            <QuickActionCard key={action.title} {...action} />
          ))}
        </div>
      </div>

      {/* Activity Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Activity */}
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-semibold text-gray-900">Recent Activity</h3>
          </div>
          <div className="divide-y divide-gray-700/50">
            <ActivityItem
              icon={Users}
              color="bg-emerald-500"
              title={<>New user registered: <span className="text-white font-medium">student@example.com</span></>}
              time="2 hours ago"
            />
            <ActivityItem
              icon={BookOpen}
              color="bg-blue-500"
              title={<>Course generated: <span className="text-white font-medium">Mathematics - Grade 5 Fractions</span></>}
              time="4 hours ago"
            />
            <ActivityItem
              icon={MessageSquare}
              color="bg-purple-500"
              title={<>Tutoring session completed: <span className="text-white font-medium">45 minutes</span></>}
              time="6 hours ago"
            />
            <ActivityItem
              icon={Sparkles}
              color="bg-amber-500"
              title={<>AI avatar created: <span className="text-white font-medium">Dr. Smith - Science</span></>}
              time="Yesterday"
            />
          </div>
          <div className="px-6 py-4 border-t border-gray-700">
            <Link
              to="/app/activity"
              className="text-sm text-indigo-400 hover:text-indigo-300 font-medium flex items-center gap-1"
            >
              View all activity
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        {/* AI Usage Summary */}
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-semibold text-gray-900">AI Usage This Month</h3>
          </div>
          <div className="p-6 space-y-4">
            {/* Usage Bar - Calls */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-400">AI Calls</span>
                <span className="text-sm text-white font-medium">742 / 1,000</span>
              </div>
              <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                <div className="h-full bg-indigo-500 rounded-full" style={{ width: '74%' }} />
              </div>
            </div>

            {/* Usage Bar - Tokens */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-400">Tokens Used</span>
                <span className="text-sm text-white font-medium">68,420 / 100,000</span>
              </div>
              <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                <div className="h-full bg-purple-500 rounded-full" style={{ width: '68%' }} />
              </div>
            </div>

            {/* Usage Bar - Avatars */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-400">Avatar Generations</span>
                <span className="text-sm text-white font-medium">12 / 50</span>
              </div>
              <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                <div className="h-full bg-emerald-500 rounded-full" style={{ width: '24%' }} />
              </div>
            </div>

            {/* Budget */}
            <div className="pt-4 border-t border-gray-700">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-400">Monthly Budget</span>
                <span className="text-lg font-semibold text-white">$24.50 / $100.00</span>
              </div>
              <p className="text-xs text-gray-500 mt-1">24.5% of budget used</p>
            </div>
          </div>
          <div className="px-6 py-4 border-t border-gray-700">
            <Link
              to="/ai-usage"
              className="text-sm text-indigo-400 hover:text-indigo-300 font-medium flex items-center gap-1"
            >
              View detailed analytics
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}