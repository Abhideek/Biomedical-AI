// frontend/src/lib/utils.ts
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatScore(score: number): string {
  return (score * 100).toFixed(1) + '%';
}

export function getRiskColor(risk: string): string {
  switch (risk.toUpperCase()) {
    case 'CONTRAINDICATED': return 'text-red-400';
    case 'HIGH': return 'text-orange-400';
    case 'MODERATE': return 'text-yellow-400';
    case 'LOW': return 'text-emerald-400';
    default: return 'text-slate-400';
  }
}

export function getRiskBadgeVariant(risk: string): 'destructive' | 'warning' | 'secondary' | 'success' {
  switch (risk.toUpperCase()) {
    case 'CONTRAINDICATED': return 'destructive';
    case 'HIGH': return 'warning';
    case 'MODERATE': return 'secondary';
    default: return 'success';
  }
}

export function getNodeColor(type: string): string {
  const colors: Record<string, string> = {
    Drug: '#38BDF8',
    Disease: '#F472B6',
    Gene: '#A78BFA',
    Protein: '#818CF8',
    Tissue: '#34D399',
    'Side Effect': '#F87171',
    SideEffect: '#F87171',
    Pathway: '#FB923C',
    Entity: '#94A3B8',
  };
  return colors[type] ?? '#94A3B8';
}

export function truncate(str: string, n: number): string {
  return str.length > n ? str.slice(0, n - 1) + '…' : str;
}

export function timeAgo(isoString: string): string {
  const date = new Date(isoString);
  const diff = Math.floor((Date.now() - date.getTime()) / 1000);
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}
