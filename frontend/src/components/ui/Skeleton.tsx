// frontend/src/components/ui/Skeleton.tsx
import React from 'react';
import { cn } from '@/lib/utils';

interface SkeletonProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'rectangular' | 'circular' | 'text';
  width?: string | number;
  height?: string | number;
}

export default function Skeleton({
  variant = 'rectangular',
  width,
  height,
  className,
  style,
  ...props
}: SkeletonProps) {
  const variantClass = {
    rectangular: 'rounded-xl',
    circular: 'rounded-full',
    text: 'rounded-md h-4',
  }[variant];

  return (
    <div
      className={cn('skeleton shrink-0', variantClass, className)}
      style={{
        width,
        height,
        ...style,
      }}
      {...props}
    />
  );
}
