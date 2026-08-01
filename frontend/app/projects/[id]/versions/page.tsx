"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, GitCompare, History, Loader2, Plus, RotateCcw } from "lucide-react";
import clsx from "clsx";
import { api, type VersionDiff } from "@/lib/api";

export default function VersionsPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [pick, setPick] = useState<number[]>([]);
  const [diff, setDiff] = useState<VersionDiff | null>(null);

  const versionsQ = useQuery({ queryKey: ["versions", id], queryFn: () => api.versions(id) });

  const snapshot = useMutation({
    mutationFn: () => api.snapshot(id, name || "snapshot"),
    onSuccess: () => {
      setName("");
      qc.invalidateQueries({ queryKey: ["versions", id] });
    },
  });

  const restore = useMutation({
    mutationFn: (n: number) => api.restoreVersion(id, n),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["project", id] });
      qc.invalidateQueries({ queryKey: ["versions", id] });
    },
  });

  const togglePick = async (n: number) => {
    const next = pick.includes(n) ? pick.filter((x) => x !== n) : [...pick, n].slice(-2);
    setPick(next);
    if (next.length === 2) {
      const [a, b] = [...next].sort((x, y) => x - y);
      setDiff(await api.diffVersions(id, a, b));
    } else {
      setDiff(null);
    }
  };

  const versions = versionsQ.data ?? [];

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-4xl px-8 py-8">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 text-sm text-accent">
              <History size={15} /> Versions
            </div>
            <h1 className="mt-0.5 text-lg font-semibold">Snapshot, compare and restore</h1>
          </div>
          <div className="flex items-center gap-2">
            <input
              className="input w-40 py-1.5 text-sm"
              placeholder="version name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            <button className="btn-primary text-sm" disabled={snapshot.isPending} onClick={() => snapshot.mutate()}>
              {snapshot.isPending ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />} Snapshot
            </button>
          </div>
        </div>

        {diff && (
          <div className="card mb-5 p-4 animate-fade-up">
            <div className="mb-3 flex items-center gap-2 text-sm font-medium">
              <GitCompare size={15} className="text-accent" /> v{diff.from} <ArrowRight size={13} /> v{diff.to}
            </div>
            <div className="grid gap-4 sm:grid-cols-3 text-xs">
              <Stat label="Concepts" from={diff.concept_count.from} to={diff.concept_count.to} />
              <Stat label="Connections" from={diff.connections.from} to={diff.connections.to} />
              <div>
                <div className="label mb-1">Framework</div>
                <div className={clsx(diff.framework.changed ? "text-warn" : "text-muted")}>
                  {diff.framework.from}
                  {diff.framework.changed && ` → ${diff.framework.to}`}
                </div>
              </div>
            </div>
            {(diff.added.length > 0 || diff.removed.length > 0) && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {diff.added.map((n) => (
                  <span key={n} className="chip !py-0.5 text-[10px] text-ok">+ {n}</span>
                ))}
                {diff.removed.map((n) => (
                  <span key={n} className="chip !py-0.5 text-[10px] text-danger">− {n}</span>
                ))}
              </div>
            )}
          </div>
        )}

        {versions.length === 0 ? (
          <div className="card p-8 text-center text-sm text-muted">
            No versions yet. Snapshot the current architecture to start a history.
          </div>
        ) : (
          <div className="space-y-2">
            <p className="text-xs text-faint">Select two versions to compare.</p>
            {versions.map((v) => (
              <div
                key={v.number}
                className={clsx(
                  "card flex items-center gap-3 p-3 transition",
                  pick.includes(v.number) && "border-accent/60",
                )}
              >
                <button
                  onClick={() => togglePick(v.number)}
                  className={clsx(
                    "flex h-7 w-7 items-center justify-center rounded-md border text-xs font-semibold",
                    pick.includes(v.number) ? "border-accent bg-accent/15 text-accent" : "border-border text-muted",
                  )}
                >
                  v{v.number}
                </button>
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-medium">{v.name || `Version ${v.number}`}</div>
                  <div className="text-[11px] text-faint">
                    {new Date(v.created_at).toLocaleString()}
                    {v.parent != null && ` · from v${v.parent}`}
                  </div>
                </div>
                <button
                  onClick={() => restore.mutate(v.number)}
                  disabled={restore.isPending}
                  className="btn-ghost text-xs"
                >
                  <RotateCcw size={13} /> Restore
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function Stat({ label, from, to }: { label: string; from: number; to: number }) {
  return (
    <div>
      <div className="label mb-1">{label}</div>
      <div className="text-muted">
        {from} {from !== to && <span className="text-fg">→ {to}</span>}
      </div>
    </div>
  );
}
