/**
 * Drug Repurposing System — Global Design Token System
 * =====================================================
 * This file is the single source of truth for the entire
 * visual identity of the application.
 *
 * ALL components must consume tokens from this file.
 * Never hardcode colors, spacing, or typography elsewhere.
 *
 * Supports:
 *   - Dark theme  (default) — deep navy, cyan/blue/purple accents
 *   - Light theme           — clean white/blue-gray, professional
 *
 * Typeface: Inter (loaded via Google Fonts in index.html)
 */

// ═══════════════════════════════════════════════════════════════
// DARK THEME PALETTE
// ═══════════════════════════════════════════════════════════════
export const dark = {
  // ── Backgrounds ─────────────────────────────────────────────
  bg: {
    /** Page background — deepest navy */
    base: "#080D1A",
    /** Surface (cards, panels) */
    surface: "#0D1424",
    /** Elevated surface (modals, dropdowns) */
    elevated: "#111B2E",
    /** Hover state surface */
    hover: "#162035",
    /** Active/selected state */
    active: "#1A2640",
    /** Overlay (for modals) */
    overlay: "rgba(8, 13, 26, 0.85)",
    /** Tooltip background */
    tooltip: "#1E2D47",
    /** Input background */
    input: "#0F1929",
    /** Sidebar background */
    sidebar: "#0A1120",
    /** Header / topbar */
    header: "rgba(8, 13, 26, 0.95)",
    /** Code block background */
    code: "#0C1520",
  },

  // ── Primary — Cyan/Blue ──────────────────────────────────────
  primary: {
    50: "#E8F8FF",
    100: "#D0F0FF",
    200: "#A1E0FF",
    300: "#63CCFF",
    400: "#22B4F5",
    500: "#0EA5E9",  // Main primary
    600: "#0284C7",
    700: "#0369A1",
    800: "#075985",
    900: "#0C4A6E",
    /** Primary brand color — bright cyan */
    DEFAULT: "#22D3EE",
    /** Slightly muted cyan */
    muted: "#0EA5E9",
    /** Primary hover */
    hover: "#06B6D4",
    /** Primary active */
    active: "#0891B2",
    /** Primary glow */
    glow: "rgba(34, 211, 238, 0.25)",
    /** Primary subtle bg */
    subtle: "rgba(34, 211, 238, 0.08)",
  },

  // ── Secondary — Purple/Violet ────────────────────────────────
  secondary: {
    50: "#F5F3FF",
    100: "#EDE9FE",
    200: "#DDD6FE",
    300: "#C4B5FD",
    400: "#A78BFA",
    500: "#8B5CF6",  // Main secondary
    600: "#7C3AED",
    700: "#6D28D9",
    800: "#5B21B6",
    900: "#4C1D95",
    DEFAULT: "#A78BFA",
    muted: "#8B5CF6",
    hover: "#7C3AED",
    glow: "rgba(167, 139, 250, 0.25)",
    subtle: "rgba(167, 139, 250, 0.08)",
  },

  // ── Accent — Electric Blue ───────────────────────────────────
  accent: {
    DEFAULT: "#3B82F6",
    hover: "#2563EB",
    glow: "rgba(59, 130, 246, 0.25)",
    subtle: "rgba(59, 130, 246, 0.08)",
  },

  // ── Semantic ─────────────────────────────────────────────────
  success: {
    DEFAULT: "#10B981",
    light: "#34D399",
    dark: "#059669",
    bg: "rgba(16, 185, 129, 0.12)",
    border: "rgba(16, 185, 129, 0.3)",
  },
  warning: {
    DEFAULT: "#F59E0B",
    light: "#FCD34D",
    dark: "#D97706",
    bg: "rgba(245, 158, 11, 0.12)",
    border: "rgba(245, 158, 11, 0.3)",
  },
  danger: {
    DEFAULT: "#EF4444",
    light: "#F87171",
    dark: "#DC2626",
    bg: "rgba(239, 68, 68, 0.12)",
    border: "rgba(239, 68, 68, 0.3)",
  },
  info: {
    DEFAULT: "#06B6D4",
    light: "#22D3EE",
    dark: "#0891B2",
    bg: "rgba(6, 182, 212, 0.12)",
    border: "rgba(6, 182, 212, 0.3)",
  },

  // ── Text ─────────────────────────────────────────────────────
  text: {
    /** Primary text — near white */
    primary: "#F0F6FF",
    /** Secondary text — light blue-gray */
    secondary: "#94A3B8",
    /** Tertiary / muted */
    tertiary: "#64748B",
    /** Disabled */
    disabled: "#3D5068",
    /** Placeholder */
    placeholder: "#4A5E78",
    /** Inverted (on colored backgrounds) */
    inverse: "#080D1A",
    /** Link */
    link: "#22D3EE",
    /** Link hover */
    linkHover: "#67E8F9",
    /** Code */
    code: "#C084FC",
    /** Heading */
    heading: "#FFFFFF",
  },

  // ── Borders ──────────────────────────────────────────────────
  border: {
    DEFAULT: "rgba(148, 163, 184, 0.12)",
    subtle: "rgba(148, 163, 184, 0.06)",
    strong: "rgba(148, 163, 184, 0.22)",
    primary: "rgba(34, 211, 238, 0.3)",
    secondary: "rgba(167, 139, 250, 0.3)",
    success: "rgba(16, 185, 129, 0.3)",
    warning: "rgba(245, 158, 11, 0.3)",
    danger: "rgba(239, 68, 68, 0.3)",
    focus: "#22D3EE",
  },

  // ── Divider ──────────────────────────────────────────────────
  divider: "rgba(148, 163, 184, 0.08)",
} as const;


// ═══════════════════════════════════════════════════════════════
// LIGHT THEME PALETTE
// ═══════════════════════════════════════════════════════════════
export const light = {
  bg: {
    base: "#F8FAFC",
    surface: "#FFFFFF",
    elevated: "#FFFFFF",
    hover: "#F1F5F9",
    active: "#E2E8F0",
    overlay: "rgba(15, 23, 42, 0.5)",
    tooltip: "#1E293B",
    input: "#FFFFFF",
    sidebar: "#F1F5F9",
    header: "rgba(248, 250, 252, 0.95)",
    code: "#F1F5F9",
  },
  primary: {
    DEFAULT: "#0EA5E9",
    muted: "#0284C7",
    hover: "#0369A1",
    active: "#075985",
    glow: "rgba(14, 165, 233, 0.2)",
    subtle: "rgba(14, 165, 233, 0.08)",
  },
  secondary: {
    DEFAULT: "#7C3AED",
    muted: "#6D28D9",
    hover: "#5B21B6",
    glow: "rgba(124, 58, 237, 0.2)",
    subtle: "rgba(124, 58, 237, 0.08)",
  },
  accent: {
    DEFAULT: "#2563EB",
    hover: "#1D4ED8",
    glow: "rgba(37, 99, 235, 0.2)",
    subtle: "rgba(37, 99, 235, 0.08)",
  },
  success: {
    DEFAULT: "#059669",
    light: "#10B981",
    dark: "#047857",
    bg: "rgba(5, 150, 105, 0.08)",
    border: "rgba(5, 150, 105, 0.25)",
  },
  warning: {
    DEFAULT: "#D97706",
    light: "#F59E0B",
    dark: "#B45309",
    bg: "rgba(217, 119, 6, 0.08)",
    border: "rgba(217, 119, 6, 0.25)",
  },
  danger: {
    DEFAULT: "#DC2626",
    light: "#EF4444",
    dark: "#B91C1C",
    bg: "rgba(220, 38, 38, 0.08)",
    border: "rgba(220, 38, 38, 0.25)",
  },
  info: {
    DEFAULT: "#0891B2",
    light: "#06B6D4",
    dark: "#0E7490",
    bg: "rgba(8, 145, 178, 0.08)",
    border: "rgba(8, 145, 178, 0.25)",
  },
  text: {
    primary: "#0F172A",
    secondary: "#475569",
    tertiary: "#94A3B8",
    disabled: "#CBD5E1",
    placeholder: "#94A3B8",
    inverse: "#FFFFFF",
    link: "#0EA5E9",
    linkHover: "#0284C7",
    code: "#7C3AED",
    heading: "#0F172A",
  },
  border: {
    DEFAULT: "#E2E8F0",
    subtle: "#F1F5F9",
    strong: "#CBD5E1",
    primary: "rgba(14, 165, 233, 0.4)",
    secondary: "rgba(124, 58, 237, 0.4)",
    success: "rgba(5, 150, 105, 0.4)",
    warning: "rgba(217, 119, 6, 0.4)",
    danger: "rgba(220, 38, 38, 0.4)",
    focus: "#0EA5E9",
  },
  divider: "#E2E8F0",
} as const;


// ═══════════════════════════════════════════════════════════════
// SPACING
// ═══════════════════════════════════════════════════════════════
export const spacing = {
  0: "0px",
  0.5: "2px",
  1: "4px",
  1.5: "6px",
  2: "8px",
  2.5: "10px",
  3: "12px",
  3.5: "14px",
  4: "16px",
  5: "20px",
  6: "24px",
  7: "28px",
  8: "32px",
  9: "36px",
  10: "40px",
  11: "44px",
  12: "48px",
  14: "56px",
  16: "64px",
  20: "80px",
  24: "96px",
  28: "112px",
  32: "128px",
  36: "144px",
  40: "160px",
  44: "176px",
  48: "192px",
  52: "208px",
  56: "224px",
  60: "240px",
  64: "256px",
  72: "288px",
  80: "320px",
  96: "384px",
} as const;


// ═══════════════════════════════════════════════════════════════
// BORDER RADIUS
// ═══════════════════════════════════════════════════════════════
export const radius = {
  none: "0px",
  sm: "4px",
  DEFAULT: "8px",
  md: "8px",
  lg: "12px",
  xl: "16px",
  "2xl": "20px",
  "3xl": "24px",
  full: "9999px",
  /** Cards */
  card: "16px",
  /** Buttons */
  button: "10px",
  /** Inputs */
  input: "10px",
  /** Badges / tags */
  badge: "6px",
  /** Modals */
  modal: "20px",
  /** Tooltips */
  tooltip: "8px",
} as const;


// ═══════════════════════════════════════════════════════════════
// SHADOWS
// ═══════════════════════════════════════════════════════════════
export const shadows = {
  // Dark theme shadows
  dark: {
    sm: "0 1px 3px rgba(0, 0, 0, 0.4), 0 1px 2px rgba(0, 0, 0, 0.3)",
    DEFAULT: "0 4px 12px rgba(0, 0, 0, 0.5), 0 2px 4px rgba(0, 0, 0, 0.4)",
    md: "0 6px 20px rgba(0, 0, 0, 0.5), 0 3px 8px rgba(0, 0, 0, 0.4)",
    lg: "0 10px 40px rgba(0, 0, 0, 0.6), 0 4px 16px rgba(0, 0, 0, 0.4)",
    xl: "0 20px 60px rgba(0, 0, 0, 0.7), 0 8px 24px rgba(0, 0, 0, 0.5)",
    card: "0 4px 20px rgba(0, 0, 0, 0.5), 0 1px 4px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255,255,255,0.04)",
    modal: "0 20px 80px rgba(0, 0, 0, 0.8), 0 8px 32px rgba(0, 0, 0, 0.6)",
    inner: "inset 0 2px 8px rgba(0, 0, 0, 0.4)",
  },
  // Light theme shadows
  light: {
    sm: "0 1px 3px rgba(15, 23, 42, 0.08), 0 1px 2px rgba(15, 23, 42, 0.05)",
    DEFAULT: "0 4px 12px rgba(15, 23, 42, 0.1), 0 2px 4px rgba(15, 23, 42, 0.06)",
    md: "0 6px 20px rgba(15, 23, 42, 0.12), 0 3px 8px rgba(15, 23, 42, 0.08)",
    lg: "0 10px 40px rgba(15, 23, 42, 0.15), 0 4px 16px rgba(15, 23, 42, 0.1)",
    xl: "0 20px 60px rgba(15, 23, 42, 0.18), 0 8px 24px rgba(15, 23, 42, 0.12)",
    card: "0 4px 20px rgba(15, 23, 42, 0.1), 0 1px 4px rgba(15, 23, 42, 0.06)",
    modal: "0 20px 80px rgba(15, 23, 42, 0.2), 0 8px 32px rgba(15, 23, 42, 0.15)",
    inner: "inset 0 2px 8px rgba(15, 23, 42, 0.08)",
  },
} as const;


// ═══════════════════════════════════════════════════════════════
// GLOW EFFECTS
// ═══════════════════════════════════════════════════════════════
export const glows = {
  // Cyan primary glow
  primary: {
    sm: "0 0 12px rgba(34, 211, 238, 0.3)",
    DEFAULT: "0 0 24px rgba(34, 211, 238, 0.4)",
    lg: "0 0 48px rgba(34, 211, 238, 0.5)",
  },
  // Purple secondary glow
  secondary: {
    sm: "0 0 12px rgba(167, 139, 250, 0.3)",
    DEFAULT: "0 0 24px rgba(167, 139, 250, 0.4)",
    lg: "0 0 48px rgba(167, 139, 250, 0.5)",
  },
  // Blue accent glow
  accent: {
    sm: "0 0 12px rgba(59, 130, 246, 0.3)",
    DEFAULT: "0 0 24px rgba(59, 130, 246, 0.4)",
    lg: "0 0 48px rgba(59, 130, 246, 0.5)",
  },
  // Success green glow
  success: {
    DEFAULT: "0 0 20px rgba(16, 185, 129, 0.35)",
  },
  // Warning amber glow
  warning: {
    DEFAULT: "0 0 20px rgba(245, 158, 11, 0.35)",
  },
  // Danger red glow
  danger: {
    DEFAULT: "0 0 20px rgba(239, 68, 68, 0.35)",
  },
} as const;


// ═══════════════════════════════════════════════════════════════
// GRADIENTS
// ═══════════════════════════════════════════════════════════════
export const gradients = {
  // Brand gradient (cyan → purple)
  brand: "linear-gradient(135deg, #22D3EE 0%, #8B5CF6 100%)",
  brandSubtle: "linear-gradient(135deg, rgba(34, 211, 238, 0.15) 0%, rgba(139, 92, 246, 0.15) 100%)",
  brandBorder: "linear-gradient(135deg, rgba(34, 211, 238, 0.4) 0%, rgba(139, 92, 246, 0.4) 100%)",

  // Primary gradient (cyan → blue)
  primary: "linear-gradient(135deg, #22D3EE 0%, #3B82F6 100%)",
  primarySubtle: "linear-gradient(135deg, rgba(34, 211, 238, 0.12) 0%, rgba(59, 130, 246, 0.12) 100%)",

  // Secondary gradient (purple → blue)
  secondary: "linear-gradient(135deg, #A78BFA 0%, #3B82F6 100%)",

  // Success gradient (teal → green)
  success: "linear-gradient(135deg, #06B6D4 0%, #10B981 100%)",

  // Background gradients
  bgDark: "linear-gradient(180deg, #080D1A 0%, #060B14 100%)",
  bgSurface: "linear-gradient(145deg, #0D1424 0%, #111B2E 100%)",

  // Hero gradient
  hero: "linear-gradient(135deg, rgba(34, 211, 238, 0.08) 0%, rgba(139, 92, 246, 0.08) 50%, rgba(59, 130, 246, 0.08) 100%)",

  // Mesh background (for hero sections)
  mesh: `
    radial-gradient(at 20% 30%, rgba(34, 211, 238, 0.12) 0px, transparent 60%),
    radial-gradient(at 80% 20%, rgba(139, 92, 246, 0.10) 0px, transparent 60%),
    radial-gradient(at 50% 80%, rgba(59, 130, 246, 0.08) 0px, transparent 60%)
  `,

  // Score gradients (for drug score bars)
  scoreHigh: "linear-gradient(90deg, #10B981 0%, #22D3EE 100%)",
  scoreMid: "linear-gradient(90deg, #F59E0B 0%, #F97316 100%)",
  scoreLow: "linear-gradient(90deg, #EF4444 0%, #F97316 100%)",

  // Sidebar gradient
  sidebar: "linear-gradient(180deg, #0A1120 0%, #080D1A 100%)",

  // Card highlight (top border sheen)
  cardTop: "linear-gradient(90deg, transparent 0%, rgba(34, 211, 238, 0.3) 50%, transparent 100%)",
} as const;


// ═══════════════════════════════════════════════════════════════
// TYPOGRAPHY
// ═══════════════════════════════════════════════════════════════
export const typography = {
  // Font families
  fontFamily: {
    sans: ["Inter", "system-ui", "-apple-system", "sans-serif"].join(", "),
    mono: ["JetBrains Mono", "Fira Code", "Consolas", "monospace"].join(", "),
    display: ["Inter", "system-ui", "sans-serif"].join(", "),
  },

  // Font sizes
  fontSize: {
    "2xs": ["10px", { lineHeight: "14px", letterSpacing: "0.02em" }],
    xs: ["11px", { lineHeight: "16px", letterSpacing: "0.01em" }],
    sm: ["13px", { lineHeight: "20px", letterSpacing: "0" }],
    base: ["14px", { lineHeight: "22px", letterSpacing: "0" }],
    md: ["15px", { lineHeight: "24px", letterSpacing: "0" }],
    lg: ["16px", { lineHeight: "26px", letterSpacing: "-0.01em" }],
    xl: ["18px", { lineHeight: "28px", letterSpacing: "-0.01em" }],
    "2xl": ["20px", { lineHeight: "30px", letterSpacing: "-0.015em" }],
    "3xl": ["24px", { lineHeight: "34px", letterSpacing: "-0.02em" }],
    "4xl": ["30px", { lineHeight: "40px", letterSpacing: "-0.025em" }],
    "5xl": ["36px", { lineHeight: "46px", letterSpacing: "-0.03em" }],
    "6xl": ["48px", { lineHeight: "58px", letterSpacing: "-0.035em" }],
    "7xl": ["60px", { lineHeight: "72px", letterSpacing: "-0.04em" }],
  },

  // Font weights
  fontWeight: {
    thin: "100",
    extralight: "200",
    light: "300",
    normal: "400",
    medium: "500",
    semibold: "600",
    bold: "700",
    extrabold: "800",
    black: "900",
  },
} as const;


// ═══════════════════════════════════════════════════════════════
// ANIMATION / TRANSITION
// ═══════════════════════════════════════════════════════════════
export const animation = {
  duration: {
    fast: "100ms",
    normal: "200ms",
    slow: "300ms",
    slower: "500ms",
  },
  easing: {
    DEFAULT: "cubic-bezier(0.4, 0, 0.2, 1)",
    in: "cubic-bezier(0.4, 0, 1, 1)",
    out: "cubic-bezier(0, 0, 0.2, 1)",
    bounce: "cubic-bezier(0.34, 1.56, 0.64, 1)",
  },
  transition: {
    DEFAULT: "all 200ms cubic-bezier(0.4, 0, 0.2, 1)",
    colors: "color 200ms ease, background-color 200ms ease, border-color 200ms ease, fill 200ms ease",
    shadow: "box-shadow 200ms ease",
    transform: "transform 200ms cubic-bezier(0.4, 0, 0.2, 1)",
  },
} as const;


// ═══════════════════════════════════════════════════════════════
// Z-INDEX SCALE
// ═══════════════════════════════════════════════════════════════
export const zIndex = {
  hide: -1,
  auto: "auto",
  base: 0,
  raised: 10,
  dropdown: 100,
  sticky: 200,
  fixed: 300,
  modalBackdrop: 400,
  modal: 500,
  popover: 600,
  tooltip: 700,
  toast: 900,
} as const;


// ═══════════════════════════════════════════════════════════════
// BREAKPOINTS
// ═══════════════════════════════════════════════════════════════
export const breakpoints = {
  sm: "640px",
  md: "768px",
  lg: "1024px",
  xl: "1280px",
  "2xl": "1536px",
} as const;


// ═══════════════════════════════════════════════════════════════
// COMPONENT TOKENS
// — specific per-component default styles
// ═══════════════════════════════════════════════════════════════
export const components = {
  // Cards
  card: {
    dark: {
      bg: dark.bg.surface,
      border: dark.border.DEFAULT,
      borderHover: dark.border.primary,
      shadow: shadows.dark.card,
      shadowHover: `${shadows.dark.card}, ${glows.primary.sm}`,
      radius: radius.card,
    },
    light: {
      bg: light.bg.surface,
      border: light.border.DEFAULT,
      borderHover: light.border.primary,
      shadow: shadows.light.card,
      radius: radius.card,
    },
  },

  // Buttons
  button: {
    radius: radius.button,
    primary: {
      dark: {
        bg: "linear-gradient(135deg, #22D3EE 0%, #3B82F6 100%)",
        text: "#080D1A",
        shadow: glows.primary.sm,
        shadowHover: glows.primary.DEFAULT,
      },
      light: {
        bg: "linear-gradient(135deg, #0EA5E9 0%, #2563EB 100%)",
        text: "#FFFFFF",
      },
    },
    secondary: {
      dark: {
        bg: dark.bg.elevated,
        border: dark.border.strong,
        text: dark.text.primary,
      },
      light: {
        bg: light.bg.surface,
        border: light.border.strong,
        text: light.text.primary,
      },
    },
    ghost: {
      dark: {
        bg: "transparent",
        hover: dark.bg.hover,
        text: dark.text.secondary,
      },
      light: {
        bg: "transparent",
        hover: light.bg.hover,
        text: light.text.secondary,
      },
    },
    danger: {
      dark: {
        bg: dark.danger.DEFAULT,
        text: "#FFFFFF",
        shadow: glows.danger.DEFAULT,
      },
      light: {
        bg: light.danger.DEFAULT,
        text: "#FFFFFF",
      },
    },
  },

  // Input fields
  input: {
    dark: {
      bg: dark.bg.input,
      border: dark.border.DEFAULT,
      borderFocus: dark.border.focus,
      text: dark.text.primary,
      placeholder: dark.text.placeholder,
      shadowFocus: `0 0 0 3px ${dark.primary.glow}`,
      radius: radius.input,
    },
    light: {
      bg: light.bg.input,
      border: light.border.DEFAULT,
      borderFocus: light.border.focus,
      text: light.text.primary,
      placeholder: light.text.placeholder,
      shadowFocus: `0 0 0 3px ${light.primary.glow}`,
      radius: radius.input,
    },
  },

  // Badges / score indicators
  badge: {
    radius: radius.badge,
    high: {
      dark: { bg: dark.success.bg, border: dark.success.border, text: dark.success.light },
      light: { bg: light.success.bg, border: light.success.border, text: light.success.dark },
    },
    medium: {
      dark: { bg: dark.warning.bg, border: dark.warning.border, text: dark.warning.light },
      light: { bg: light.warning.bg, border: light.warning.border, text: light.warning.dark },
    },
    low: {
      dark: { bg: dark.danger.bg, border: dark.danger.border, text: dark.danger.light },
      light: { bg: light.danger.bg, border: light.danger.border, text: light.danger.dark },
    },
    drug: {
      dark: { bg: dark.primary.subtle, border: dark.border.primary, text: dark.primary.DEFAULT },
      light: { bg: light.primary.subtle, border: light.border.primary, text: light.primary.DEFAULT },
    },
    disease: {
      dark: { bg: dark.secondary.subtle, border: dark.border.secondary, text: dark.secondary.DEFAULT },
      light: { bg: light.secondary.subtle, border: light.border.secondary, text: light.secondary.DEFAULT },
    },
    gene: {
      dark: { bg: "rgba(16, 185, 129, 0.1)", border: "rgba(16, 185, 129, 0.3)", text: "#34D399" },
      light: { bg: "rgba(5, 150, 105, 0.08)", border: "rgba(5, 150, 105, 0.3)", text: "#059669" },
    },
  },

  // Sidebar
  sidebar: {
    dark: {
      bg: dark.bg.sidebar,
      width: "256px",
      collapsedWidth: "68px",
      border: dark.border.DEFAULT,
      itemHover: dark.bg.hover,
      itemActive: dark.primary.subtle,
      itemActiveText: dark.primary.DEFAULT,
      itemActiveBorder: dark.primary.DEFAULT,
    },
    light: {
      bg: light.bg.sidebar,
      width: "256px",
      collapsedWidth: "68px",
      border: light.border.DEFAULT,
      itemHover: light.bg.hover,
      itemActive: light.primary.subtle,
      itemActiveText: light.primary.DEFAULT,
    },
  },

  // 3D Knowledge Graph nodes
  graph: {
    nodes: {
      drug: { color: "#22D3EE", emissive: "#0891B2", size: 1.0 },
      disease: { color: "#A78BFA", emissive: "#7C3AED", size: 1.2 },
      gene: { color: "#34D399", emissive: "#059669", size: 0.8 },
      pathway: { color: "#F59E0B", emissive: "#D97706", size: 0.7 },
      symptom: { color: "#F87171", emissive: "#DC2626", size: 0.6 },
    },
    edges: {
      treats: "#22D3EE",
      binds: "#34D399",
      inhibits: "#F87171",
      activates: "#F59E0B",
      associated: "#94A3B8",
    },
    bg: "#04080F",
    fog: "#04080F",
    ambient: "#1B2A4A",
  },
} as const;


// ═══════════════════════════════════════════════════════════════
// THEME OBJECT — convenience export
// ═══════════════════════════════════════════════════════════════
export const theme = {
  dark,
  light,
  spacing,
  radius,
  shadows,
  glows,
  gradients,
  typography,
  animation,
  zIndex,
  breakpoints,
  components,
} as const;

export type Theme = typeof theme;
export type ThemeMode = "dark" | "light";
export type ColorScheme = typeof dark | typeof light;

export default theme;
