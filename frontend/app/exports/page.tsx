"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileJson, FolderKanban, Loader2, Upload } from "lucide-react";
import { api } from "@/lib/api";
import { EmptyState } from "@/components/ui/EmptyState";

export default function ExportsPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const { data: projects } = useQuery({ queryKey: ["projects"], queryFn: api.listProjects });

  const importMut = useMutation({
    mutationFn: (spec: unknown) => api.importProject(spec),
    onSuccess: (spec) => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      router.push(`/projects/${spec.id}/canvas`);
    },
    onError: (e: Error) => setError(e.message),
  });

  const onFile = async (file: File) => {
    setError(null);
    try {
      const text = await file.text();
      importMut.mutate(JSON.parse(text));
    } catch {
      setError("That file isn't valid JSON.");
    }
  };

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-4xl px-8 py-10">
        <h1 className="text-xl font-semibold tracking-tight">Exports & Import</h1>
        <p className="text-sm text-muted">
          Export a complete standalone repository as a ZIP, or the portable
          <code className="mx-1 font-mono text-xs">project.sutradhar.json</code> — and re-import anywhere.
        </p>

        {/* Import */}
        <div
          className="mt-6 flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-surface/40 p-8 text-center transition hover:border-accent/50"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (e.dataTransfer.files[0]) onFile(e.dataTransfer.files[0]);
          }}
        >
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-accent/15 text-accent">
            {importMut.isPending ? <Loader2 size={22} className="animate-spin" /> : <Upload size={22} />}
          </div>
          <div className="text-sm font-medium">Import a portable project</div>
          <p className="mt-1 text-xs text-muted">Drop a project.sutradhar.json here, or</p>
          <button className="btn-outline mt-3 text-xs" onClick={() => fileRef.current?.click()}>
            Choose file
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="application/json,.json"
            className="hidden"
            onChange={(e) => e.target.files?.[0] && onFile(e.target.files[0])}
          />
          {error && <p className="mt-2 text-xs text-danger">{error}</p>}
        </div>

        {/* Export list */}
        <h2 className="mb-3 mt-8 text-sm font-semibold text-muted">Export a project</h2>
        {projects && projects.length > 0 ? (
          <div className="space-y-2">
            {projects.map((p) => (
              <div key={p.id} className="card flex items-center gap-3 p-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-surface-3 text-accent">
                  <FolderKanban size={16} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{p.name}</div>
                  <div className="text-[11px] text-faint">{p.concepts} concepts · {p.framework}</div>
                </div>
                <a href={api.exportSpecUrl(p.id)} download className="btn-ghost text-xs">
                  <FileJson size={13} /> JSON
                </a>
                <a href={api.exportZipUrl(p.id)} className="btn-outline text-xs">
                  <Download size={13} /> ZIP
                </a>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            icon={Download}
            title="No projects to export"
            description="Create a project first — then export its repository or portable spec."
          />
        )}
        <p className="mt-3 text-[11px] text-faint">
          ZIP export requires generating the project first (Code tab). Portable JSON is always available.
        </p>
      </div>
    </div>
  );
}
