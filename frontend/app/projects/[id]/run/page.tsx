"use client";

import { useMemo, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  ChevronRight,
  Cpu,
  Database,
  FileDown,
  Loader2,
  Play,
  Upload,
  UserCheck,
  Wrench,
  XCircle,
  Zap,
} from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";
import { FlowCanvas } from "@/components/canvas/FlowCanvas";
import { useRunStream, type RunEvent } from "@/hooks/useRunStream";

export default function RunPage() {
  const { id } = useParams<{ id: string }>();
  const { data: spec } = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });
  const { state, start, resume } = useRunStream(id);
  const [mode, setMode] = useState<"simulate" | "live">("simulate");
  const [amount, setAmount] = useState("75000");
  const [selected, setSelected] = useState<string | null>(null);
  const [uploaded, setUploaded] = useState<{ files: string[]; rows: Record<string, unknown>[] } | null>(null);
  const [uploadErr, setUploadErr] = useState<string | null>(null);
  const [criteria, setCriteria] = useState("");
  const [manualInput, setManualInput] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const hasHuman = useMemo(() => (spec?.concepts.humans.length ?? 0) > 0, [spec]);
  const hasAmountRule = useMemo(
    () => spec?.concepts.rules.some((r) => (r.expression ?? "").includes("amount")) ?? false,
    [spec],
  );
  const hasFileTrigger = useMemo(
    () => spec?.concepts.triggers.some((t) => t.kind === "file-upload") ?? false,
    [spec],
  );
  // A manual (non-file) trigger needs a place to type/paste the run input.
  const hasManualTrigger = useMemo(
    () =>
      !hasFileTrigger &&
      (spec?.concepts.triggers.length === 0 ||
        (spec?.concepts.triggers.some((t) => !t.kind || t.kind === "manual") ?? false)),
    [spec, hasFileTrigger],
  );
  // Does the workflow have an AI worker that scores/screens/ranks? If so the criteria /
  // job description is important — surface it prominently and warn when it's empty.
  const hasScorer = useMemo(
    () =>
      spec?.concepts.workers.some(
        (w) =>
          w.worker_type !== "deterministic" &&
          /scor|screen|evaluat|rank|match|assess|grade|shortlist/i.test(
            `${w.name} ${w.goal ?? ""} ${w.display_name}`,
          ),
      ) ?? false,
    [spec],
  );

  const onPickFiles = async (files: FileList) => {
    setUploadErr(null);
    try {
      const results = await Promise.all(Array.from(files).map((f) => api.uploadRunFile(id, f)));
      setUploaded((prev) => ({
        files: [...(prev?.files ?? []), ...results.map((r) => r.filename)],
        rows: [...(prev?.rows ?? []), ...results.flatMap((r) => r.rows)],
      }));
    } catch (e) {
      setUploadErr((e as Error).message);
    }
  };

  if (!spec) return <div className="grid-bg h-full animate-pulse-soft" />;

  const input: Record<string, unknown> = {};
  if (hasAmountRule && amount) input.amount = Number(amount);
  if (uploaded) input.rows = uploaded.rows;
  if (criteria.trim()) input.criteria = criteria.trim();
  if (hasManualTrigger && manualInput.trim()) {
    // Accept a JSON object (used directly) or plain text (wrapped as {input, text}).
    try {
      const parsed = JSON.parse(manualInput);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) Object.assign(input, parsed);
      else input.input = parsed;
    } catch {
      input.input = manualInput.trim();
      input.text = manualInput.trim();
    }
  }

  const running = state.status === "running";

  return (
    <div className="flex h-full">
      <div className="relative min-w-0 flex-1">
        {spec.concepts.workers.length === 0 ? (
          <div className="grid-bg flex h-full flex-col items-center justify-center gap-3 text-center">
            <Play size={34} className="text-faint" />
            <div className="text-sm font-medium">Nothing to run yet</div>
            <p className="max-w-xs text-sm text-muted">Design the architecture first, then run it here.</p>
            <Link href={`/projects/${id}/architect?run=1`} className="btn-primary text-sm">
              Run the architect
            </Link>
          </div>
        ) : (
          <FlowCanvas spec={spec} selectedId={selected} onSelect={setSelected} onChanged={() => {}} execStatus={state.nodeStatus} />
        )}
      </div>

      {/* Run control + timeline */}
      <aside className="flex w-[360px] shrink-0 flex-col border-l border-border bg-surface">
        <div className="border-b border-border p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold">Execution</h2>
            <StatusPill status={state.status} />
          </div>

          <div className="mb-3 flex gap-1.5">
            {(["simulate", "live"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={clsx("chip flex-1 justify-center capitalize", mode === m && "border-accent/60 text-accent")}
              >
                {m}
              </button>
            ))}
          </div>
          <p className="mb-3 text-[11px] text-faint">
            {mode === "simulate"
              ? "Deterministic dry-run — instant, offline, no model calls."
              : "AI workers call your local Ollama models. Slower, real outputs."}
          </p>

          {hasFileTrigger && (
            <div className="mb-3">
              <span className="label">Input files</span>
              {uploaded && uploaded.rows.length > 0 ? (
                <div className="mt-1 rounded-md border border-border bg-surface-2 px-3 py-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-fg">
                      <FileDown size={13} className="text-accent" /> {uploaded.files.length} file
                      {uploaded.files.length === 1 ? "" : "s"} · {uploaded.rows.length} rows
                    </span>
                    <div className="flex gap-2">
                      <button className="text-accent hover:underline" onClick={() => fileRef.current?.click()}>+ add</button>
                      <button className="text-faint hover:text-fg" onClick={() => setUploaded(null)}>clear</button>
                    </div>
                  </div>
                  <div className="mt-1 truncate text-[11px] text-faint">{uploaded.files.join(", ")}</div>
                </div>
              ) : (
                <button
                  onClick={() => fileRef.current?.click()}
                  className="mt-1 flex w-full items-center justify-center gap-2 rounded-md border border-dashed border-border-strong px-3 py-2.5 text-xs text-muted transition hover:border-accent/60 hover:text-fg"
                >
                  <Upload size={14} /> Choose files (images, CSV, PDF, TXT)
                </button>
              )}
              <input
                ref={fileRef}
                type="file"
                multiple
                accept=".csv,.tsv,.json,.txt,.md,.pdf,.png,.jpg,.jpeg,.webp,.gif,image/*,text/csv,application/json,application/pdf"
                className="hidden"
                onChange={(e) => e.target.files?.length && onPickFiles(e.target.files)}
              />
              {uploadErr && <span className="mt-1 block text-[11px] text-danger">{uploadErr}</span>}
            </div>
          )}

          {(hasFileTrigger || hasScorer) && (
            <label className="mb-3 block">
              <span className="label">
                Job description / scoring criteria{" "}
                {hasScorer ? <span className="text-warn">(needed to score)</span> : <span className="text-faint">(optional)</span>}
              </span>
              <textarea
                className={clsx(
                  "input mt-1 min-h-[72px] resize-y",
                  hasScorer && !criteria.trim() && "border-warn/50",
                )}
                placeholder="Paste the job description (or scoring criteria). Each item is scored 0–100 against it."
                value={criteria}
                onChange={(e) => setCriteria(e.target.value)}
              />
              {hasScorer && !criteria.trim() && (
                <span className="mt-1 block text-[11px] text-warn">
                  Without this, the AI worker only labels items — it can’t score or rank them.
                </span>
              )}
            </label>
          )}

          {hasManualTrigger && (
            <label className="mb-3 block">
              <span className="label">Input <span className="text-faint">(text or JSON)</span></span>
              <textarea
                className="input mt-1 min-h-[64px] resize-y font-mono text-xs"
                placeholder={'Type input for the workflow. Plain text, or a JSON object like {"amount": 5000}'}
                value={manualInput}
                onChange={(e) => setManualInput(e.target.value)}
              />
              <span className="mt-1 block text-[11px] text-faint">
                A JSON object is passed as-is; plain text becomes {"{ input: … }"}.
              </span>
            </label>
          )}

          {hasAmountRule && (
            <label className="mb-3 block">
              <span className="label">Invoice amount (₹)</span>
              <input
                type="number"
                className="input mt-1"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
              />
              <span className="mt-1 block text-[11px] text-faint">
                Above ₹50,000 routes through {hasHuman ? "finance approval" : "the amount rule"}.
              </span>
            </label>
          )}

          <button
            className="btn-primary w-full text-sm disabled:opacity-50"
            disabled={running || (hasFileTrigger && !uploaded?.rows.length)}
            onClick={() => start(mode, input)}
          >
            {running ? <Loader2 size={15} className="animate-spin" /> : <Play size={15} />}
            {running ? "Running…" : hasFileTrigger && !uploaded?.rows.length ? "Choose file(s) first" : "Start run"}
          </button>
        </div>

        {/* Human approval */}
        {state.awaitingHuman && (
          <div className="border-b border-border bg-human/5 p-4 animate-fade-up">
            <div className="mb-2 flex items-center gap-2 text-sm font-medium text-human">
              <UserCheck size={15} /> {state.awaitingHuman.label}
            </div>
            <p className="mb-3 text-xs text-muted">The workflow is paused, waiting for a human decision.</p>
            <div className="flex gap-2">
              <button onClick={() => resume("approve")} className="btn-primary flex-1 text-sm">
                <Check size={14} /> Approve
              </button>
              <button
                onClick={() => resume("reject")}
                className="btn-outline flex-1 text-sm text-danger hover:bg-danger/10"
              >
                <XCircle size={14} /> Reject
              </button>
            </div>
          </div>
        )}

        {/* Timeline */}
        <div className="min-h-0 flex-1 overflow-y-auto p-3">
          <div className="mb-2 px-1 text-[11px] font-medium uppercase tracking-wide text-faint">Timeline</div>
          {state.events.length === 0 ? (
            <div className="px-1 text-xs text-faint">Events will stream here as the workflow runs.</div>
          ) : (
            <div className="space-y-0.5">
              {state.events.map((ev, i) => (
                <TimelineRow
                  key={i}
                  ev={ev}
                  active={ev.concept_id === selected}
                  onClick={() => ev.concept_id && setSelected(ev.concept_id)}
                />
              ))}
              {state.status === "completed" && (
                <div className="mt-2 flex items-center gap-2 rounded-md bg-ok/10 px-3 py-2 text-xs text-ok">
                  <CheckCircle2 size={14} /> Workflow completed{state.tokens ? ` · ${state.tokens} tokens` : ""}
                </div>
              )}
              {state.files.length > 0 && (
                <div className="mt-2 rounded-md border border-border bg-surface-2 px-3 py-2.5">
                  <div className="mb-1.5 flex items-center gap-1.5 text-xs font-medium text-fg">
                    <FileDown size={13} className="text-accent" /> Files written
                  </div>
                  {state.files.map((f) => (
                    <div key={f.path} className="font-mono text-[11px] text-muted">
                      {shortPath(f.path)} <span className="text-faint">· {(f.bytes / 1024).toFixed(1)} KB</span>
                    </div>
                  ))}
                </div>
              )}
              {state.status === "failed" && (
                <div className="mt-2 flex items-center gap-2 rounded-md bg-danger/10 px-3 py-2 text-xs text-danger">
                  <AlertTriangle size={14} /> {state.error}
                </div>
              )}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}

function StatusPill({ status }: { status: string }) {
  const map: Record<string, { label: string; cls: string }> = {
    idle: { label: "Idle", cls: "text-faint" },
    running: { label: "Running", cls: "text-accent" },
    waiting_human: { label: "Awaiting human", cls: "text-human" },
    completed: { label: "Completed", cls: "text-ok" },
    failed: { label: "Failed", cls: "text-danger" },
  };
  const m = map[status] ?? map.idle;
  return <span className={clsx("chip", m.cls)}>{m.label}</span>;
}

const EVENT_META: Record<string, { icon: typeof Zap; text: (e: RunEvent) => string; muted?: boolean }> = {
  node_started: { icon: ChevronRight, text: (e) => e.label ?? "Started", muted: true },
  node_completed: { icon: Check, text: (e) => `${e.label} completed` },
  node_failed: { icon: XCircle, text: (e) => `${e.label} failed` },
  skill_called: { icon: Wrench, text: (e) => `Skill: ${e.label}${e.payload?.simulated ? " (simulated)" : ""}` },
  knowledge_retrieved: { icon: Database, text: () => `Retrieved knowledge` },
  model_requested: { icon: Cpu, text: (e) => `Model: ${e.payload?.model ?? ""} (${e.payload?.tokens ?? 0} tok)` },
  output_validated: { icon: CheckCircle2, text: () => "Output validated", muted: true },
  file_written: { icon: FileDown, text: (e) => `Wrote file → ${shortPath(e.payload?.path as string)}` },
  rule_unresolved: { icon: AlertTriangle, text: (e) => `Rule unresolved: ${e.label}` },
  human_requested: { icon: UserCheck, text: (e) => `Awaiting: ${e.label}` },
  human_resolved: { icon: UserCheck, text: (e) => `${e.label} resolved` },
  run_completed: { icon: CheckCircle2, text: () => "Run completed", muted: true },
  run_failed: { icon: XCircle, text: (e) => e.label ?? "Run failed" },
};

function shortPath(p?: string) {
  if (!p) return "";
  return p.replace(/^\/Users\/[^/]+/, "~");
}

function TimelineRow({ ev, active, onClick }: { ev: RunEvent; active: boolean; onClick: () => void }) {
  const meta = EVENT_META[ev.type];
  if (!meta) return null;
  const Icon = meta.icon;
  const branch = ev.payload?.branch as string | undefined;
  return (
    <button
      onClick={onClick}
      className={clsx(
        "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition",
        active ? "bg-surface-2" : "hover:bg-surface-2",
        meta.muted ? "text-faint" : "text-muted",
      )}
    >
      <Icon size={13} className="shrink-0" />
      <span className="flex-1 truncate">{meta.text(ev)}</span>
      {branch && (
        <span className={clsx("rounded px-1 text-[10px]", branch === "true" ? "bg-ok/15 text-ok" : "bg-surface-3")}>
          {branch}
        </span>
      )}
    </button>
  );
}
