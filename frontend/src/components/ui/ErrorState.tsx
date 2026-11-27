// frontend/src/components/ui/ErrorState.tsx
import React, { ElementType } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import Button from './Button';

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
  icon?: ElementType;
}

export default function ErrorState({
  title = 'Service Unavailable',
  message = 'Failed to load biomedical prediction data. Please check connection status and retry.',
  onRetry,
  icon: Icon = AlertTriangle,
}: ErrorStateProps) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      className="flex flex-col items-center justify-center p-10 text-center card border-red-500/20 max-w-lg mx-auto my-8"
      style={{ background: 'rgba(239, 68, 68, 0.04)' }}
    >
      <div className="w-14 h-14 rounded-2xl flex items-center justify-center mb-4 bg-red-500/10 border border-red-500/20">
        <Icon size={26} className="text-red-400" />
      </div>
      <h3 className="text-lg font-bold mb-2 text-red-400">{title}</h3>
      <p className="text-sm max-w-md mb-6" style={{ color: 'var(--text-secondary)' }}>
        {message}
      </p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry} className="gap-2">
          <RefreshCw size={14} />
          <span>Retry Request</span>
        </Button>
      )}
    </motion.div>
  );
}
