// frontend/src/components/layout/Sidebar.tsx
import { NavLink, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Network, MessageSquarePlus, Info,
  ChevronLeft, ChevronRight, FlaskConical,
  Activity, Wifi, WifiOff,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

const navItems = [
  { to: '/',         icon: LayoutDashboard,     label: 'Dashboard'   },
  { to: '/graph',    icon: Network,             label: '3D Graph'    },
  { to: '/feedback', icon: MessageSquarePlus,   label: 'Feedback'    },
  { to: '/about',    icon: Info,                label: 'About'       },
];

export default function Sidebar({ collapsed, onToggle }: SidebarProps) {
  const location = useLocation();

  const { data: health, isLoading: healthLoading, isError: healthError } = useQuery({
    queryKey: ['health'],
    queryFn: api.getHealth,
    refetchInterval: 10_000,
    retry: 1,
  });

  const llmStatusRaw = (health?.components?.llm_status || '').toLowerCase();
  const llmOnline = llmStatusRaw.includes('online');
  const llmOffline = llmStatusRaw.includes('offline') || llmStatusRaw.includes('unreachable');
  const llmChecking = healthLoading || (healthError && !health);

  return (
    <motion.aside
      animate={{ width: collapsed ? 68 : 240 }}
      transition={{ type: 'spring', stiffness: 280, damping: 32 }}
      className="hidden md:flex fixed left-0 top-0 h-screen z-30 flex-col select-none"
      style={{ background: 'var(--gradient-sidebar)' }}
      aria-label="Main navigation"
    >
      {/* Top border glow */}
      <div className="absolute inset-y-0 right-0 w-px"
           style={{ background: 'linear-gradient(180deg,transparent 0%,rgba(56,189,248,0.3) 30%,rgba(167,139,250,0.2) 70%,transparent 100%)' }} />

      {/* ─── Logo / Brand ─── */}
      <div className="flex items-center gap-3 px-4 py-5 border-b" style={{ borderColor: 'var(--border)' }}>
        <div className="relative shrink-0 w-8 h-8 rounded-lg flex items-center justify-center"
             style={{ background: 'var(--gradient-brand)' }}>
          <FlaskConical size={16} className="text-white" />
          <div className="absolute inset-0 rounded-lg animate-pulse-glow" />
        </div>
        <AnimatePresence>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -8 }}
              transition={{ duration: 0.18 }}
              className="overflow-hidden"
            >
              <p className="text-sm font-bold gradient-text leading-tight">Drug Repurposing</p>
              <p className="text-2xs" style={{ color: 'var(--text-muted)' }}>Biomedical AI Platform</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* ─── Navigation ─── */}
      <nav className="flex-1 overflow-y-auto px-2 py-4 space-y-1" role="navigation">
        {navItems.map(({ to, icon: Icon, label }) => {
          const isActive = to === '/' ? location.pathname === '/' : location.pathname.startsWith(to);
          return (
            <NavLink
              key={to}
              to={to}
              className={cn(
                'group flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 focus-ring',
                isActive
                  ? 'nav-active'
                  : 'hover:bg-slate-200/70 dark:hover:bg-white/5',
              )}
              aria-current={isActive ? 'page' : undefined}
              title={collapsed ? label : undefined}
            >
              <Icon
                size={18}
                className={cn(
                  'shrink-0 transition-colors',
                  isActive ? 'text-sky-500 dark:text-sky-400' : 'text-slate-500 group-hover:text-slate-800 dark:group-hover:text-slate-200'
                )}
              />
              <AnimatePresence>
                {!collapsed && (
                  <motion.span
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.15 }}
                    style={{ color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)' }}
                  >
                    {label}
                  </motion.span>
                )}
              </AnimatePresence>
            </NavLink>
          );
        })}
      </nav>

      {/* ─── LLM Status Card ─── */}
      <AnimatePresence>
        {!collapsed && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 8 }}
            className="m-3 p-3 rounded-xl border"
            style={{ borderColor: 'var(--border)', background: 'var(--bg-elevated)' }}
          >
            <div className="flex items-center gap-2 mb-1.5">
              <div
                className={cn(
                  'w-1.5 h-1.5 rounded-full',
                  llmOnline
                    ? 'bg-emerald-400'
                    : llmOffline
                    ? 'bg-amber-400'
                    : llmChecking
                    ? 'bg-sky-400 animate-pulse'
                    : 'bg-slate-500'
                )}
                style={
                  llmOnline
                    ? { boxShadow: '0 0 6px #34d399' }
                    : llmOffline
                    ? { boxShadow: '0 0 6px #fbbf24' }
                    : undefined
                }
              />
              <span className="text-xs font-semibold" style={{ color: 'var(--text-secondary)' }}>
                LLM Mode
              </span>
            </div>
            {llmOnline ? (
              <>
                <div className="flex items-center gap-1.5">
                  <Wifi size={12} className="text-emerald-500 dark:text-emerald-400 shrink-0" />
                  <p className="text-2xs font-bold" style={{ color: 'var(--text-primary)' }}>
                    Phi-3 mini (Ollama)
                  </p>
                </div>
                <p className="text-2xs font-semibold text-emerald-600 dark:text-emerald-400 mt-0.5">
                  {llmStatusRaw.includes('missing') ? 'Online (Pull phi3:mini)' : 'Online'}
                </p>
              </>
            ) : llmOffline ? (
              <>
                <div className="flex items-center gap-1.5">
                  <Activity size={12} className="text-amber-500 dark:text-amber-400 shrink-0" />
                  <p className="text-2xs font-bold" style={{ color: 'var(--text-primary)' }}>
                    Phi-3 mini (Ollama)
                  </p>
                </div>
                <p className="text-2xs font-semibold text-amber-600 dark:text-amber-400 mt-0.5">
                  Ollama Offline (:11434)
                </p>
                <p className="text-2xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                  Run: ollama serve
                </p>
              </>
            ) : llmChecking ? (
              <p className="text-2xs font-medium" style={{ color: 'var(--text-muted)' }}>
                Checking Ollama status...
              </p>
            ) : (
              <>
                <div className="flex items-center gap-1.5">
                  <WifiOff size={12} className="text-slate-400 shrink-0" />
                  <p className="text-2xs font-medium" style={{ color: 'var(--text-primary)' }}>
                    Disabled
                  </p>
                </div>
                <p className="text-2xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                  Predictions fully active
                </p>
              </>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      {/* ─── Collapse Toggle ─── */}
      <button
        onClick={onToggle}
        className="mx-auto mb-4 flex items-center justify-center w-7 h-7 rounded-full border transition-all duration-200 focus-ring hover:border-sky-400 hover:text-sky-400"
        style={{ borderColor: 'var(--border)', color: 'var(--text-muted)' }}
        aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
      >
        {collapsed ? <ChevronRight size={13} /> : <ChevronLeft size={13} />}
      </button>
    </motion.aside>
  );
}
