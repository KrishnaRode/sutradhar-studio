import type { Config } from "tailwindcss";

/**
 * Colors are driven by CSS variables (see app/globals.css) so a single token set
 * powers both dark and light themes. We never hard-code hex in components.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "rgb(var(--bg) / <alpha-value>)",
        surface: "rgb(var(--surface) / <alpha-value>)",
        "surface-2": "rgb(var(--surface-2) / <alpha-value>)",
        "surface-3": "rgb(var(--surface-3) / <alpha-value>)",
        border: "rgb(var(--border) / <alpha-value>)",
        "border-strong": "rgb(var(--border-strong) / <alpha-value>)",
        fg: "rgb(var(--fg) / <alpha-value>)",
        muted: "rgb(var(--muted) / <alpha-value>)",
        faint: "rgb(var(--faint) / <alpha-value>)",
        accent: "rgb(var(--accent) / <alpha-value>)",
        "accent-2": "rgb(var(--accent-2) / <alpha-value>)",
        "accent-fg": "rgb(var(--accent-fg) / <alpha-value>)",
        // Concept semantics
        manager: "rgb(var(--c-manager) / <alpha-value>)",
        worker: "rgb(var(--c-worker) / <alpha-value>)",
        skill: "rgb(var(--c-skill) / <alpha-value>)",
        knowledge: "rgb(var(--c-knowledge) / <alpha-value>)",
        rule: "rgb(var(--c-rule) / <alpha-value>)",
        human: "rgb(var(--c-human) / <alpha-value>)",
        trigger: "rgb(var(--c-trigger) / <alpha-value>)",
        output: "rgb(var(--c-output) / <alpha-value>)",
        // Status semantics
        ok: "rgb(var(--s-ok) / <alpha-value>)",
        warn: "rgb(var(--s-warn) / <alpha-value>)",
        danger: "rgb(var(--s-danger) / <alpha-value>)",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        sm: "var(--r-sm)",
        DEFAULT: "var(--r)",
        md: "var(--r-md)",
        lg: "var(--r-lg)",
        xl: "var(--r-xl)",
      },
      boxShadow: {
        e1: "var(--e1)",
        e2: "var(--e2)",
        e3: "var(--e3)",
        glow: "0 0 0 1px rgb(var(--accent) / 0.3), 0 0 24px -6px rgb(var(--accent) / 0.5)",
      },
      transitionDuration: {
        fast: "120ms",
        DEFAULT: "200ms",
        slow: "360ms",
      },
      keyframes: {
        "fade-up": {
          from: { opacity: "0", transform: "translateY(6px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        "pulse-soft": {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.45" },
        },
        dash: { to: { strokeDashoffset: "-16" } },
      },
      animation: {
        "fade-up": "fade-up 0.36s cubic-bezier(0.22,1,0.36,1) both",
        "pulse-soft": "pulse-soft 1.6s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

export default config;
