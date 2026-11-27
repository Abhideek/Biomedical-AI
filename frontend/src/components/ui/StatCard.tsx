// frontend/src/components/ui/StatCard.tsx
import { motion } from 'framer-motion';
import { ReactNode, ElementType } from 'react';
import { cn } from '@/lib/utils';

interface StatCardProps {
  label: string;
  value: string | number;
  icon?: ElementType;
  delta?: string;
  deltaPositive?: boolean;
  accent?: 'blue' | 'purple' | 'green' | 'pink';
  loading?: boolean;
  className?: string;
}

const accentMap = {
  blue:   { text: 'text-sky-400',     bg: 'rgba(56,189,248,0.12)',   border: 'rgba(56,189,248,0.2)' },
  purple: { text: 'text-violet-400',  bg: 'rgba(167,139,250,0.12)',  border: 'rgba(167,139,250,0.2)' },
  green:  { text: 'text-emerald-400', bg: 'rgba(52,211,153,0.12)',   border: 'rgba(52,211,153,0.2)' },
  pink:   { text: 'text-pink-400',    bg: 'rgba(244,114,182,0.12)',  border: 'rgba(244,114,182,0.2)' },
};

export default function StatCard({
  label, value, icon: Icon, delta, deltaPositive, accent = 'blue', loading, className,
}: StatCardProps) {
  const a = accentMap[accent];

  return (
    <motion.div
      whileHover={{ y: -2, scale: 1.01 }}
      transition={{ type: 'spring', stiffness: 400, damping: 30 }}
      className={cn('card card-glow relative overflow-hidden group', className)}
      style={{ borderColor: a.border }}
    >
      {/* Background accent */}
      <div className="absolute -right-6 -top-6 w-24 h-24 rounded-full opacity-10 blur-2xl"
           style={{ background: a.bg.replace('0.12', '1') }} />

      {loading ? (
        <div className="space-y-3">
          <div className="skeleton h-4 w-20" />
          <div className="skeleton h-8 w-28" />
        </div>
      ) : (
        <>
          <div className="flex items-start justify-between">
            <p className="text-xs font-semibold tracking-wide uppercase"
               style={{ color: 'var(--text-muted)' }}>
              {label}
            </p>
            {Icon && (
              <div className="p-2 rounded-lg" style={{ background: a.bg }}>
                <Icon size={15} className={a.text} />
              </div>
            )}
          </div>
          <p className="text-3xl font-bold mt-2 font-mono tabular-nums"
             style={{ color: 'var(--text-primary)' }}>
            {value}
          </p>
          {delta && (
            <p className={cn('text-xs mt-1 font-medium', deltaPositive ? 'text-emerald-400' : 'text-red-400')}>
              {deltaPositive ? '↑' : '↓'} {delta}
            </p>
          )}
        </>
      )}
    </motion.div>
  );
}
