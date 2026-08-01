"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import {
  Download,
  FlaskConical,
  FolderKanban,
  Home,
  LayoutGrid,
  type LucideIcon,
  Play,
  Plus,
  Search,
  Settings,
  Sun,
} from "lucide-react";
import { useTheme } from "@/stores/useTheme";

interface Cmd {
  id: string;
  label: string;
  hint?: string;
  icon: LucideIcon;
  run: () => void;
}

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const router = useRouter();
  const toggleTheme = useTheme((s) => s.toggle);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((o) => !o);
      }
      if (e.key === "Escape") setOpen(false);
    };
    const onOpen = () => setOpen(true);
    window.addEventListener("keydown", onKey);
    window.addEventListener("open-command-palette", onOpen as EventListener);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("open-command-palette", onOpen as EventListener);
    };
  }, []);

  const go = (href: string) => () => {
    router.push(href);
    setOpen(false);
  };

  const commands: Cmd[] = useMemo(
    () => [
      { id: "new", label: "Create project", hint: "Describe an idea or start visually", icon: Plus, run: go("/projects/new") },
      { id: "home", label: "Go to Home", icon: Home, run: go("/") },
      { id: "projects", label: "Open Projects", icon: FolderKanban, run: go("/projects") },
      { id: "templates", label: "Browse Templates", icon: LayoutGrid, run: go("/templates") },
      { id: "runs", label: "Open Runs", icon: Play, run: go("/runs") },
      { id: "tests", label: "Open Tests", icon: FlaskConical, run: go("/tests") },
      { id: "exports", label: "Open Exports", icon: Download, run: go("/exports") },
      { id: "settings", label: "Open Settings", icon: Settings, run: go("/settings") },
      { id: "theme", label: "Toggle theme", icon: Sun, run: () => { toggleTheme(); setOpen(false); } },
    ],
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  const filtered = commands.filter((c) => c.label.toLowerCase().includes(q.toLowerCase()));

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="fixed inset-0 z-[100] flex items-start justify-center bg-black/40 pt-[14vh]"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={() => setOpen(false)}
        >
          <motion.div
            className="glass w-full max-w-xl overflow-hidden rounded-xl shadow-e3"
            initial={{ opacity: 0, y: -8, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.98 }}
            transition={{ duration: 0.16 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-border px-4">
              <Search size={16} className="text-faint" />
              <input
                autoFocus
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Type a command…"
                className="w-full bg-transparent py-3.5 text-sm outline-none placeholder:text-faint"
                onKeyDown={(e) => {
                  if (e.key === "Enter" && filtered[0]) filtered[0].run();
                }}
              />
              <kbd className="chip font-mono text-[10px]">ESC</kbd>
            </div>
            <div className="max-h-80 overflow-y-auto p-1.5">
              {filtered.length === 0 && (
                <div className="px-3 py-6 text-center text-sm text-faint">No matching command</div>
              )}
              {filtered.map((c) => (
                <button
                  key={c.id}
                  onClick={c.run}
                  className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm hover:bg-surface-2"
                >
                  <c.icon size={16} />
                  <span className="flex-1">{c.label}</span>
                  {c.hint && <span className="text-xs text-faint">{c.hint}</span>}
                </button>
              ))}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
