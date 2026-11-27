// frontend/src/components/ui/ThemeToggle.tsx
import { Sun, Moon } from 'lucide-react';
import { motion } from 'framer-motion';
import { useThemeStore } from '@/store/theme';

export default function ThemeToggle() {
  const { theme, toggleTheme } = useThemeStore();

  return (
    <button
      onClick={toggleTheme}
      className="relative flex items-center w-12 h-6 rounded-full border transition-all duration-300 focus-ring overflow-hidden"
      style={{
        background: theme === 'dark' ? 'rgba(56,189,248,0.15)' : 'rgba(251,191,36,0.15)',
        borderColor: theme === 'dark' ? 'rgba(56,189,248,0.3)' : 'rgba(251,191,36,0.3)',
      }}
      aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
      aria-checked={theme === 'light'}
      role="switch"
    >
      <motion.div
        animate={{ x: theme === 'dark' ? 2 : 22 }}
        transition={{ type: 'spring', stiffness: 400, damping: 30 }}
        className="absolute w-5 h-5 rounded-full flex items-center justify-center shadow"
        style={{
          background: theme === 'dark' ? '#38bdf8' : '#fbbf24',
        }}
      >
        {theme === 'dark'
          ? <Moon size={11} className="text-navy-950" />
          : <Sun size={11} className="text-navy-950" />
        }
      </motion.div>
    </button>
  );
}
