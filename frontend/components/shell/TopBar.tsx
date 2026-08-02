"use client";

import { useQuery } from "@tanstack/react-query";
import { Command, Moon, Sun } from "lucide-react";
import { api } from "@/lib/api";
import { useTheme } from "@/stores/useTheme";
import { LogoMark, Wordmark } from "@/components/brand/Logo";
import { OllamaBadge } from "./OllamaBadge";

export function TopBar() {
  const theme = useTheme((s) => s.theme);
  const toggle = useTheme((s) => s.toggle);
  const { data: status } = useQuery({
    queryKey: ["ollama-status"],
    queryFn: api.ollamaStatus,
    refetchInterval: 15_000,
  });

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-border bg-surface/60 px-4 backdrop-blur">
      <div className="flex items-center gap-2.5">
        <LogoMark size={26} />
        <Wordmark className="text-[21px]" />
        <span className="chip ml-1 hidden sm:inline-flex">Local AI · No API key</span>
      </div>
      <div className="flex items-center gap-2">
        <OllamaBadge status={status} />
        <button
          onClick={() => window.dispatchEvent(new CustomEvent("open-command-palette"))}
          className="btn-ghost hidden items-center gap-2 text-xs sm:inline-flex"
          title="Command palette"
        >
          <Command size={14} /> <kbd className="font-mono text-[11px]">⌘K</kbd>
        </button>
        <button onClick={toggle} className="btn-ghost h-9 w-9 !px-0" title="Toggle theme">
          {theme === "light" ? <Moon size={16} /> : <Sun size={16} />}
        </button>
      </div>
    </header>
  );
}
