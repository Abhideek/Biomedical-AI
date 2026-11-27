// frontend/src/components/ui/FeatureCard.tsx
import React, { ElementType, ReactNode } from 'react';
import { motion } from 'framer-motion';
import { cn } from '@/lib/utils';
import { ArrowUpRight } from 'lucide-react';

interface FeatureCardProps {
  title: string;
  description: string;
  icon: ElementType;
  accent?: 'blue' | 'purple' | 'green' | 'pink';
  href?: string;
  onClick?: () => void;
  badge?: string;
  children?: ReactNode;
  className?: string;
}

const accentMap = {
  blue: {
    text: 'text-sky-400',
    bg: 'rgba(56,189,248,0.12)',
    border: 'rgba(56,189,248,0.25)',
    glow: 'rgba(56,189,248,0.15)',
  },
  purple: {
    text: 'text-violet-400',
    bg: 'rgba(167,139,250,0.12)',
    border: 'rgba(167,139,250,0.25)',
    glow: 'rgba(167,139,250,0.15)',
  },
  green: {
    text: 'text-emerald-400',
    bg: 'rgba(52,211,153,0.12)',
    border: 'rgba(52,211,153,0.25)',
    glow: 'rgba(52,211,153,0.15)',
  },
  pink: {
    text: 'text-pink-400',
    bg: 'rgba(244,114,182,0.12)',
    border: 'rgba(244,114,182,0.25)',
    glow: 'rgba(244,114,182,0.15)',
  },
};

export default function FeatureCard({
  title,
  description,
  icon: Icon,
  accent = 'blue',
  href,
  onClick,
  badge,
  children,
  className,
}: FeatureCardProps) {
  const a = accentMap[accent];

  return (
    <motion.div
      whileHover={{ y: -3, scale: 1.01 }}
      transition={{ type: 'spring', stiffness: 350, damping: 25 }}
      onClick={onClick}
      className={cn(
        'card card-glow relative flex flex-col justify-between overflow-hidden p-6 cursor-pointer group',
        className
      )}
      style={{ borderColor: a.border }}
    >
      {/* Background glow orb */}
      <div
        className="absolute -right-8 -bottom-8 w-32 h-32 rounded-full opacity-10 blur-3xl pointer-events-none transition-opacity duration-300 group-hover:opacity-25"
        style={{ background: a.glow.replace('0.15', '1') }}
      />

      <div>
        <div className="flex items-center justify-between mb-4">
          <div className="p-3 rounded-xl" style={{ background: a.bg }}>
            <Icon size={22} className={a.text} />
          </div>
          <div className="flex items-center gap-2">
            {badge && (
              <span
                className="text-2xs font-semibold px-2 py-0.5 rounded-full uppercase tracking-wider"
                style={{ background: a.bg, color: a.text.replace('text-', '') }}
              >
                {badge}
              </span>
            )}
            <ArrowUpRight
              size={18}
              className="text-slate-500 opacity-0 -translate-x-1 translate-y-1 transition-all duration-200 group-hover:opacity-100 group-hover:translate-x-0 group-hover:translate-y-0 group-hover:text-sky-400"
            />
          </div>
        </div>

        <h3 className="text-lg font-bold mb-2 group-hover:text-sky-400 transition-colors" style={{ color: 'var(--text-primary)' }}>
          {title}
        </h3>
        <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
          {description}
        </p>
      </div>

      {children && <div className="mt-4 pt-4 border-t border-border">{children}</div>}
    </motion.div>
  );
}
