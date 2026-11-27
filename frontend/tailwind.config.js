// frontend/tailwind.config.js
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: ['selector', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        // CSS var bridge — components can use these Tailwind tokens
        border: 'rgb(var(--border-rgb) / <alpha-value>)',
        'border-hover': 'rgb(var(--border-hover-rgb) / <alpha-value>)',
        surface: 'rgb(var(--bg-surface-rgb) / <alpha-value>)',
        elevated: 'rgb(var(--bg-elevated-rgb) / <alpha-value>)',
        'text-primary': 'var(--text-primary)',
        'text-secondary': 'var(--text-secondary)',
        'text-muted': 'var(--text-muted)',
        brand: {
          blue:   '#38bdf8',
          purple: '#a78bfa',
          pink:   '#f472b6',
          teal:   '#34d399',
        },
        navy: {
          950: '#020817',
          900: '#0a1628',
          800: '#0f2040',
          700: '#0d1f38',
          600: '#112544',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Menlo', 'monospace'],
      },
      fontSize: {
        '2xs': ['0.65rem', { lineHeight: '1rem' }],
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
      boxShadow: {
        'glow-blue':   '0 0 20px rgba(56, 189, 248, 0.25)',
        'glow-purple': '0 0 20px rgba(167, 139, 250, 0.25)',
        'card':        '0 4px 24px rgba(0,0,0,0.4)',
      },
      backgroundImage: {
        'brand-gradient': 'linear-gradient(135deg,#38bdf8 0%,#818cf8 50%,#a78bfa 100%)',
        'dark-card':      'linear-gradient(145deg,#0d1f38 0%,#0a1628 100%)',
      },
      animation: {
        'pulse-glow':   'pulseGlow 3s ease-in-out infinite',
        'fade-in':      'fadeIn 0.4s ease forwards',
        'fade-in-up':   'fadeInUp 0.45s ease forwards',
        'slide-left':   'slideInLeft 0.35s ease forwards',
        float:          'float 4s ease-in-out infinite',
        shimmer:        'shimmer 1.6s ease-in-out infinite',
      },
      keyframes: {
        pulseGlow: {
          '0%,100%': { boxShadow: '0 0 8px rgba(56,189,248,0.2)'  },
          '50%':      { boxShadow: '0 0 24px rgba(56,189,248,0.45)' },
        },
        fadeIn: {
          from: { opacity: '0' },
          to:   { opacity: '1' },
        },
        fadeInUp: {
          from: { opacity: '0', transform: 'translateY(16px)' },
          to:   { opacity: '1', transform: 'translateY(0)'    },
        },
        slideInLeft: {
          from: { opacity: '0', transform: 'translateX(-24px)' },
          to:   { opacity: '1', transform: 'translateX(0)'     },
        },
        float: {
          '0%,100%': { transform: 'translateY(0)'   },
          '50%':      { transform: 'translateY(-6px)' },
        },
        shimmer: {
          '0%':   { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition:  '200% 0' },
        },
      },
    },
  },
  plugins: [],
};
