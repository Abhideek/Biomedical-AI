// frontend/src/store/theme.ts
// Zustand theme store — persists dark/light preference

import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export type Theme = 'dark' | 'light';

interface ThemeStore {
  theme: Theme;
  toggleTheme: () => void;
  setTheme: (t: Theme) => void;
}

export const useThemeStore = create<ThemeStore>()(
  persist(
    (set, get) => ({
      theme: 'dark',
      toggleTheme: () => {
        const next = get().theme === 'dark' ? 'light' : 'dark';
        set({ theme: next });
        document.documentElement.setAttribute('data-theme', next);
      },
      setTheme: (t) => {
        set({ theme: t });
        document.documentElement.setAttribute('data-theme', t);
      },
    }),
    { name: 'drug-repurposing-theme' }
  )
);

// Apply saved theme on page load
export function applyStoredTheme(): void {
  const stored = localStorage.getItem('drug-repurposing-theme');
  let theme: Theme = 'dark';
  try {
    const parsed = JSON.parse(stored || '{}');
    if (parsed?.state?.theme) theme = parsed.state.theme;
  } catch {}
  document.documentElement.setAttribute('data-theme', theme);
}
