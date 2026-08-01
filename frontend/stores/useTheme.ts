"use client";

import { create } from "zustand";

type Theme = "dark" | "light" | "system";

interface ThemeState {
  theme: Theme;
  set: (t: Theme) => void;
  toggle: () => void;
  init: () => void;
}

function apply(theme: Theme) {
  if (typeof document === "undefined") return;
  const resolved =
    theme === "system"
      ? matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light"
      : theme;
  document.documentElement.classList.toggle("light", resolved === "light");
}

export const useTheme = create<ThemeState>((set, get) => ({
  theme: "dark",
  init: () => {
    const stored = (localStorage.getItem("sutradhar-theme") as Theme) || "dark";
    set({ theme: stored });
    apply(stored);
  },
  set: (t) => {
    localStorage.setItem("sutradhar-theme", t);
    apply(t);
    set({ theme: t });
  },
  toggle: () => {
    const next = get().theme === "light" ? "dark" : "light";
    get().set(next);
  },
}));
