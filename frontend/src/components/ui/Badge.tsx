// frontend/src/components/ui/Badge.tsx
import { cn } from '@/lib/utils';
import { ReactNode } from 'react';

type Variant = 'drug' | 'disease' | 'gene' | 'tissue' | 'success' | 'warning' | 'error' | 'info' | 'muted';

interface BadgeProps {
  children: ReactNode;
  variant?: Variant;
  className?: string;
}

export default function Badge({ children, variant = 'info', className }: BadgeProps) {
  return (
    <span className={cn('badge', `badge-${variant}`, className)}>
      {children}
    </span>
  );
}

// Status dot indicator
export function StatusIndicator({
  status, label,
}: { status: 'online' | 'offline' | 'degraded'; label: string }) {
  const colors = {
    online:   { dot: '#34d399', glow: '#34d399' },
    offline:  { dot: '#f87171', glow: '#f87171' },
    degraded: { dot: '#fbbf24', glow: '#fbbf24' },
  };
  const c = colors[status];
  return (
    <span className="inline-flex items-center gap-1.5 text-xs" style={{ color: 'var(--text-secondary)' }}>
      <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{
        background: c.dot,
        boxShadow: `0 0 6px ${c.glow}`,
      }} />
      {label}
    </span>
  );
}
