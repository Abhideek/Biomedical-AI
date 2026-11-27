// frontend/src/components/ui/EmptyState.tsx
import React, { ElementType, ReactNode } from 'react';
import { motion } from 'framer-motion';
import { FlaskConical } from 'lucide-react';
import Button from './Button';

interface EmptyStateProps {
  title?: string;
  description?: string;
  icon?: ElementType;
  actionLabel?: string;
  onAction?: () => void;
  children?: ReactNode;
}

export default function EmptyState({
  title = 'No Data Found',
  description = 'No matching biomedical records or candidates were found for your query.',
  icon: Icon = FlaskConical,
  actionLabel,
  onAction,
  children,
}: EmptyStateProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col items-center justify-center p-12 text-center card border-dashed max-w-md mx-auto my-8"
      style={{ borderColor: 'var(--border)' }}
    >
      <div
        className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4"
        style={{ background: 'var(--accent-blue-dim)' }}
      >
        <Icon size={28} className="text-sky-400" />
      </div>
      <h3 className="text-lg font-bold mb-1" style={{ color: 'var(--text-primary)' }}>
        {title}
      </h3>
      <p className="text-sm max-w-sm mb-6" style={{ color: 'var(--text-secondary)' }}>
        {description}
      </p>
      {actionLabel && onAction && (
        <Button variant="secondary" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
      {children}
    </motion.div>
  );
}
