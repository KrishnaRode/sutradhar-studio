"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Boxes,
  Download,
  FlaskConical,
  FolderKanban,
  Home,
  Play,
  Settings,
  Sparkles,
  Wrench,
  Database,
  LayoutGrid,
} from "lucide-react";
import clsx from "clsx";

const ITEMS = [
  { href: "/", label: "Home", icon: Home },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/templates", label: "Templates", icon: LayoutGrid },
  { href: "/library/workers", label: "Worker Library", icon: Boxes },
  { href: "/library/skills", label: "Skill Library", icon: Wrench },
  { href: "/library/knowledge", label: "Knowledge", icon: Database },
  { href: "/runs", label: "Runs", icon: Play },
  { href: "/tests", label: "Tests", icon: FlaskConical },
  { href: "/exports", label: "Exports", icon: Download },
];

export function NavRail() {
  const path = usePathname();
  return (
    <nav className="flex w-[68px] flex-col items-center gap-1 border-r border-border bg-surface py-3">
      <Link href="/" className="group mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-accent/15 text-accent transition hover:bg-accent/25">
        <Sparkles size={20} className="transition group-hover:scale-110" />
      </Link>
      <div className="flex flex-1 flex-col items-center gap-1">
        {ITEMS.map((it) => {
          const active = it.href === "/" ? path === "/" : path.startsWith(it.href);
          return (
            <Link
              key={it.href}
              href={it.href}
              title={it.label}
              className={clsx(
                "group relative flex h-11 w-11 items-center justify-center rounded-lg transition",
                active ? "bg-surface-3 text-fg" : "text-faint hover:bg-surface-2 hover:text-fg",
              )}
            >
              {active && (
                <span className="absolute left-0 h-5 w-0.5 -translate-x-[9px] rounded-full bg-accent" />
              )}
              <it.icon size={19} />
              <span className="pointer-events-none absolute left-[52px] z-50 whitespace-nowrap rounded-md border border-border bg-surface-3 px-2 py-1 text-xs font-medium opacity-0 shadow-e2 transition group-hover:opacity-100">
                {it.label}
              </span>
            </Link>
          );
        })}
      </div>
      <Link
        href="/settings"
        title="Settings"
        className={clsx(
          "flex h-11 w-11 items-center justify-center rounded-lg transition",
          path.startsWith("/settings") ? "bg-surface-3 text-fg" : "text-faint hover:bg-surface-2 hover:text-fg",
        )}
      >
        <Settings size={19} />
      </Link>
    </nav>
  );
}
