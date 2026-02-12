import { Shield, User, Crown } from 'lucide-react';

interface RoleBadgeProps {
  role: string;
  className?: string;
}

export default function RoleBadge({ role, className = '' }: RoleBadgeProps) {
  const roleConfig = {
    superadmin: {
      icon: Crown,
      color: 'bg-red-500/10 border-red-500/30 text-red-400',
      label: 'Super Admin',
    },
    admin: {
      icon: Shield,
      color: 'bg-indigo-500/10 border-indigo-500/30 text-indigo-400',
      label: 'Admin',
    },
    teacher: {
      icon: User,
      color: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400',
      label: 'Teacher',
    },
    student: {
      icon: User,
      color: 'bg-blue-500/10 border-blue-500/30 text-blue-400',
      label: 'Student',
    },
  };

  const config = roleConfig[role as keyof typeof roleConfig] || roleConfig.student;
  const Icon = config.icon;

  return (
    <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 border rounded-md ${config.color} ${className}`}>
      <Icon className="w-3.5 h-3.5" />
      <span className="text-xs font-medium">{config.label}</span>
    </div>
  );
}
