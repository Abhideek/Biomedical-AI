// frontend/src/components/layout/MobileNav.tsx
import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Network,
  MessageSquarePlus,
  Info,
  Sparkles,
} from 'lucide-react';
import { cn } from '@/lib/utils';

export default function MobileNav() {
  const location = useLocation();

  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/graph', label: '3D Graph', icon: Network },
    { to: '/feedback', label: 'Feedback', icon: MessageSquarePlus },
    { to: '/about', label: 'About', icon: Info },
  ];

  return (
    <nav
      className="md:hidden fixed bottom-0 left-0 right-0 z-40 border-t backdrop-blur-xl px-2 py-2 flex items-center justify-around"
      style={{
        background: 'var(--bg-topbar)',
        borderColor: 'var(--border)',
      }}
      aria-label="Mobile Navigation"
    >
      {navItems.map(({ to, label, icon: Icon }) => {
        const isActive = to === '/' ? location.pathname === '/' : location.pathname.startsWith(to);
        return (
          <NavLink
            key={to}
            to={to}
            className={cn(
              'flex flex-col items-center justify-center py-1 px-3 rounded-xl transition-all duration-150',
              isActive
                ? 'text-sky-500 dark:text-sky-400 font-bold bg-sky-500/10 dark:bg-sky-400/10'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            )}
          >
            <Icon size={18} className={isActive ? 'text-sky-500 dark:text-sky-400' : 'text-slate-500 dark:text-slate-400'} />
            <span className="text-2xs mt-1 font-medium">{label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}
