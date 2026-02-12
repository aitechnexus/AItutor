import { Building2 } from 'lucide-react';

interface TenantBadgeProps {
  tenantName: string;
  tenantId: string;
  className?: string;
}

export default function TenantBadge({ tenantName, tenantId, className = '' }: TenantBadgeProps) {
  return (
    <div className={`flex items-center gap-2 px-3 py-1.5 bg-purple-500/10 border border-purple-500/30 rounded-lg ${className}`}>
      <Building2 className="w-4 h-4 text-purple-400" />
      <div className="flex flex-col">
        <span className="text-sm font-medium text-purple-300">{tenantName}</span>
        <span className="text-xs text-purple-400/70">{tenantId.substring(0, 8)}...</span>
      </div>
    </div>
  );
}
