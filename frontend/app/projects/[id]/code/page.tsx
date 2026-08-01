"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Code2,
  Download,
  FileJson,
  Hammer,
  Loader2,
  Play,
} from "lucide-react";
import clsx from "clsx";
import { api, type GenerationResult } from "@/lib/api";
import { FileTree } from "@/components/code/FileTree";
import { CodeViewer } from "@/components/code/CodeViewer";

const PHASES = [
  "Assembling project specification",
  "Writing skeleton and contracts",
  "Generating workers, rules and skills",
  "Composing the orchestrator",
  "Static validation (syntax, imports)",
  "Runtime validation (smoke test)",
];

export default function CodePage() {
  const { id } = useParams<{ id: string }>();
  const [result, setResult] = useState<GenerationResult | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  const manifestQ = useQuery({
    queryKey: ["manifest", id],
    queryFn: () => api.manifest(id),
    retry: false,
  });

  const fileQ = useQuery({
    queryKey: ["genfile", id, selected],
    queryFn: () => api.readGeneratedFile(id, selected!),
    enabled: !!selected,
  });

  const generate = useMutation({
    mutationFn: () => api.generate(id),
    onSuccess: (r) => {
      setResult(r);
      if (r.manifest[0]) setSelected(r.manifest.find((m) => m.path.endsWith("main.py"))?.path ?? r.manifest[0].path);
      manifestQ.refetch();
    },
  });

  const paths = result?.manifest.map((m) => m.path) ?? manifestQ.data?.manifest.map((m) => m.path) ?? [];

  useEffect(() => {
    if (!selected && paths.length) {
      setSelected(paths.find((p) => p.endsWith("main.py")) ?? paths[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paths.length]);

  const hasGenerated = paths.length > 0;

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex shrink-0 items-center justify-between border-b border-border px-4 py-2.5">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-sm font-medium">
            <Code2 size={16} className="text-accent" /> Generated project
          </div>
          {result && <ValidationBadge result={result} />}
        </div>
        <div className="flex items-center gap-2">
          {hasGenerated && (
            <>
              <a href={api.exportSpecUrl(id)} download className="btn-ghost text-xs">
                <FileJson size={14} /> Portable JSON
              </a>
              <a href={api.exportZipUrl(id)} className="btn-outline text-xs">
                <Download size={14} /> Download ZIP
              </a>
            </>
          )}
          <button className="btn-primary text-sm disabled:opacity-50" disabled={generate.isPending} onClick={() => generate.mutate()}>
            {generate.isPending ? <Loader2 size={15} className="animate-spin" /> : <Hammer size={15} />}
            {hasGenerated ? "Regenerate" : "Generate project"}
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="flex min-h-0 flex-1">
        {generate.isPending ? (
          <div className="flex flex-1 items-center justify-center">
            <div className="w-80">
              <div className="mb-4 flex items-center gap-2 text-sm font-medium">
                <Loader2 size={16} className="animate-spin text-accent" /> Compiling repository…
              </div>
              <div className="space-y-2">
                {PHASES.map((p, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-muted animate-fade-up" style={{ animationDelay: `${i * 90}ms` }}>
                    <span className="h-1.5 w-1.5 rounded-full bg-accent/60" /> {p}
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : !hasGenerated ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-border bg-surface-2 text-accent">
              <Code2 size={26} />
            </div>
            <div className="text-base font-semibold">No generated project yet</div>
            <p className="max-w-sm text-sm text-muted">
              A staged compiler turns this architecture into a complete, standalone repository —
              runnable without Sutradhar, validated by its own smoke test.
            </p>
            <button className="btn-primary text-sm" onClick={() => generate.mutate()}>
              <Hammer size={15} /> Generate project
            </button>
          </div>
        ) : (
          <>
            <aside className="w-64 shrink-0 overflow-y-auto border-r border-border bg-surface px-1.5 py-1">
              <FileTree paths={paths} selected={selected} onSelect={setSelected} />
            </aside>
            <div className="min-w-0 flex-1">
              {fileQ.data ? (
                <div className="flex h-full flex-col">
                  <div className="flex items-center gap-2 border-b border-border px-4 py-1.5 font-mono text-xs text-muted">
                    {selected}
                  </div>
                  <div className="min-h-0 flex-1">
                    <CodeViewer content={fileQ.data.content} />
                  </div>
                </div>
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-faint">
                  {fileQ.isFetching ? <Loader2 size={16} className="animate-spin" /> : "Select a file"}
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {/* Runtime output */}
      {result && result.runtime.output && (
        <div className="shrink-0 border-t border-border bg-surface px-4 py-2 font-mono text-[11px] text-muted">
          <span className={clsx(result.runtime.status === "ok" ? "text-ok" : "text-danger")}>
            {result.runtime.status === "ok" ? "✓" : "✗"} runtime:
          </span>{" "}
          {result.runtime.output.split("\n").slice(-1)[0]}
        </div>
      )}
    </div>
  );
}

function ValidationBadge({ result }: { result: GenerationResult }) {
  const ok = result.status === "ok";
  return (
    <div className={clsx("chip", ok ? "text-ok" : "text-danger")}>
      {ok ? <CheckCircle2 size={13} /> : <AlertTriangle size={13} />}
      {result.file_count} files · {ok ? "validated" : "issues"}
      {result.runtime.status === "ok" && (
        <span className="flex items-center gap-1 text-ok">
          <Play size={11} /> smoke ✓
        </span>
      )}
    </div>
  );
}
