"use client";

import { useId } from "react";
import clsx from "clsx";

/**
 * Thread-Knot mark — an endless woven loop (the "sutra" tied into an infinity),
 * teal → indigo → violet neon on the brand gradient. Brand colors are constant across
 * light/dark; the glow softens automatically on light surfaces.
 */
export function LogoMark({ size = 28, glow = true }: { size?: number; glow?: boolean }) {
  const uid = useId().replace(/:/g, "");
  const g = `lg-${uid}`;
  const f = `lgf-${uid}`;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 88 88"
      role="img"
      aria-label="Sutradhar"
      style={glow ? { filter: "drop-shadow(0 0 6px rgb(45 212 191 / 0.35))" } : undefined}
    >
      <defs>
        <linearGradient id={g} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#2DD4BF" />
          <stop offset="0.6" stopColor="#6366F1" />
          <stop offset="1" stopColor="#A78BFA" />
        </linearGradient>
        <filter id={f} x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="2.2" result="b" />
          <feMerge>
            <feMergeNode in="b" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <g filter={glow ? `url(#${f})` : undefined} fill="none" stroke={`url(#${g})`} strokeWidth="5.5" strokeLinecap="round">
        <path d="M44 44 C44 28,18 28,18 44 C18 60,44 60,44 44 C44 28,70 28,70 44 C70 60,44 60,44 44 Z" />
      </g>
      <g fill="#dff7f2" filter={glow ? `url(#${f})` : undefined}>
        <circle cx="18" cy="44" r="3.4" />
        <circle cx="70" cy="44" r="3.4" />
        <circle cx="44" cy="44" r="4" />
      </g>
    </svg>
  );
}

/** Neon Futura wordmark. `muted` renders the "Studio" suffix in a quieter tone. */
export function Wordmark({ className, showStudio = true }: { className?: string; showStudio?: boolean }) {
  return (
    <span className={clsx("brand-wordmark", className)}>
      Sutradhar
      {showStudio && <span className="brand-studio">&nbsp;Studio</span>}
    </span>
  );
}
