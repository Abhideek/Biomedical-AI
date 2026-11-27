// frontend/src/components/layout/TopBar.tsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Settings, User, Bell } from 'lucide-react';
import { motion } from 'framer-motion';
import ThemeToggle from '@/components/ui/ThemeToggle';
import { cn } from '@/lib/utils';

interface TopBarProps {
  sidebarCollapsed: boolean;
}

export default function TopBar({ sidebarCollapsed }: TopBarProps) {
  const [query, setQuery] = useState('');
  const [focused, setFocused] = useState(false);
  const navigate = useNavigate();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      navigate(`/?disease=${encodeURIComponent(query.trim())}`);
      setQuery('');
    }
  };

  const suggestions = [
    "Alzheimer's Disease", 'Parkinson\'s Disease', 'Type 2 Diabetes',
    'Breast Cancer', 'Rheumatoid Arthritis',
  ];

  const filtered = focused && query.length > 1
    ? suggestions.filter(s => s.toLowerCase().includes(query.toLowerCase()))
    : [];

  return (
    <header
      className={`fixed top-0 right-0 z-20 flex items-center gap-4 px-4 sm:px-6 h-14 border-b backdrop-blur-md transition-all duration-300 left-0 ${
        sidebarCollapsed ? 'md:left-[68px]' : 'md:left-[240px]'
      }`}
      style={{
        borderColor: 'var(--border)',
        background: 'var(--bg-topbar)',
      }}
      role="banner"
    >
      {/* ── Search ── */}
      <div className="relative flex-1 max-w-md">
        <form onSubmit={handleSearch}>
          <div className={cn(
            'flex items-center gap-2 rounded-lg px-3 py-2 transition-all duration-200 border',
            focused ? 'border-sky-400/50 shadow-glow-blue' : 'border-transparent',
          )} style={{ background: 'var(--bg-elevated)' }}>
            <Search size={14} style={{ color: 'var(--text-muted)' }} />
            <input
              value={query}
              onChange={e => setQuery(e.target.value)}
              onFocus={() => setFocused(true)}
              onBlur={() => setTimeout(() => setFocused(false), 150)}
              placeholder="Search disease or drug…"
              className="flex-1 bg-transparent text-sm outline-none"
              style={{ color: 'var(--text-primary)' }}
              aria-label="Search disease or drug"
            />
          </div>
        </form>

        {/* Dropdown suggestions */}
        {filtered.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            className="absolute top-full left-0 right-0 mt-1 rounded-xl border overflow-hidden z-50"
            style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border)' }}
          >
            {filtered.map(s => (
              <button
                key={s}
                className="w-full text-left px-4 py-2.5 text-sm transition-colors hover:bg-slate-100 dark:hover:bg-white/5 focus-ring"
                style={{ color: 'var(--text-secondary)' }}
                onClick={() => { setQuery(s); setFocused(false); navigate(`/?disease=${encodeURIComponent(s)}`); }}
              >
                <span style={{ color: 'var(--accent-blue)' }}>→</span>{' '}{s}
              </button>
            ))}
          </motion.div>
        )}
      </div>

      {/* ── Right Controls ── */}
      <div className="flex items-center gap-2 ml-auto">
        <ThemeToggle />

        <button
          className="btn-ghost p-2 rounded-lg focus-ring"
          aria-label="Notifications"
        >
          <Bell size={16} style={{ color: 'var(--text-secondary)' }} />
        </button>

        <button
          className="btn-ghost p-2 rounded-lg focus-ring"
          aria-label="Settings"
          onClick={() => navigate('/about')}
        >
          <Settings size={16} style={{ color: 'var(--text-secondary)' }} />
        </button>

        {/* Avatar */}
        <button
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg border transition-all duration-200 hover:border-sky-400/40 focus-ring"
          style={{ borderColor: 'var(--border)', background: 'var(--bg-elevated)' }}
          aria-label="User profile"
        >
          <div className="w-6 h-6 rounded-full flex items-center justify-center"
               style={{ background: 'var(--gradient-brand)' }}>
            <User size={12} className="text-white" />
          </div>
          <span className="text-xs font-medium hidden sm:block" style={{ color: 'var(--text-secondary)' }}>
            Researcher
          </span>
        </button>
      </div>
    </header>
  );
}
