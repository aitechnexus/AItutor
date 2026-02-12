import { Zap, AlertTriangle } from 'lucide-react';

interface QuotaChipProps {
  used: number;
  total: number;
  label?: string;
  className?: string;
}

export default function QuotaChip({ used, total, label = 'Credits', className = '' }: QuotaChipProps) {
  const percentage = (used / total) * 100;
  const isWarning = percentage >= 80;
  const isDanger = percentage >= 95;

  return (
    <div
      className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border ${
        isDanger
          ? 'bg-red-500/10 border-red-500/30'
          : isWarning
          ? 'bg-amber-500/10 border-amber-500/30'
          : 'bg-emerald-500/10 border-emerald-500/30'
      } ${className}`}
    >
      {isDanger || isWarning ? (
        <AlertTriangle className={`w-4 h-4 ${isDanger ? 'text-red-400' : 'text-amber-400'}`} />
      ) : (
        <Zap className="w-4 h-4 text-emerald-400" />
      )}
      <div className="flex flex-col">
        <span className="text-xs text-gray-400">{label}</span>
        <span
          className={`text-sm font-semibold ${
            isDanger ? 'text-red-400' : isWarning ? 'text-amber-400' : 'text-emerald-400'
          }`}
        >
          {used.toLocaleString()} / {total.toLocaleString()}
        </span>
      </div>
    </div>
  );
}
