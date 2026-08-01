"use client";

import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { api } from "@/lib/api";

const TABS = [
  { seg: "architect", label: "Architect" },
  { seg: "canvas", label: "Canvas" },
  { seg: "run", label: "Run" },
  { seg: "debug", label: "Debug" },
  { seg: "tests", label: "Tests" },
  { seg: "code", label: "Code" },
  { seg: "versions", label: "Versions" },
  { seg: "present", label: "Present" },
];

export default function ProjectLayout({ children }: { children: React.ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const path = usePathname();
  const { data } = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });

  return (
    <div className="flex h-full flex-col">
      <div className="flex shrink-0 items-center gap-4 border-b border-border bg-surface/40 px-5">
        <Link href="/projects" className="text-xs text-faint hover:text-fg">
          Projects
        </Link>
        <span className="text-faint">/</span>
        <span className="truncate text-sm font-semibold">{data?.meta.name ?? "…"}</span>
        <nav className="ml-4 flex items-center gap-0.5 overflow-x-auto">
          {TABS.map((t) => {
            const href = `/projects/${id}/${t.seg}`;
            const active = path.startsWith(href);
            return (
              <Link
                key={t.seg}
                href={href}
                className={clsx(
                  "relative whitespace-nowrap px-3 py-3.5 text-sm transition",
                  active ? "text-fg" : "text-faint hover:text-muted",
                )}
              >
                {t.label}
                {active && <span className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-accent" />}
              </Link>
            );
          })}
        </nav>
      </div>
      <div className="min-h-0 flex-1">{children}</div>
    </div>
  );
}
