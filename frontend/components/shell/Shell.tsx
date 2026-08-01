"use client";

import { useEffect } from "react";
import { useTheme } from "@/stores/useTheme";
import { NavRail } from "./NavRail";
import { TopBar } from "./TopBar";
import { CommandPalette } from "./CommandPalette";

export function Shell({ children }: { children: React.ReactNode }) {
  const init = useTheme((s) => s.init);
  useEffect(() => init(), [init]);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-bg text-fg">
      <NavRail />
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <main className="relative min-h-0 flex-1 overflow-hidden">{children}</main>
      </div>
      <CommandPalette />
    </div>
  );
}
