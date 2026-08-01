"use client";

import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LayoutGrid, Loader2, type LucideIcon, PencilLine, Sparkles, Square } from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";

const EXAMPLES = [
  "Build a local invoice-processing app that extracts fields from PDFs, validates vendors, asks finance to approve amounts over ₹50,000, updates the ERP, and generates an audit report.",
  "Build a customer-support system that classifies a request, searches uploaded docs, drafts a reply, validates quality, and asks a human before sending.",
  "Build a research assistant that plans a query, searches sources, and writes a cited summary as a markdown report.",
];

type Mode = "describe" | "template" | "visual";

function NewProjectInner() {
  const router = useRouter();
  const qc = useQueryClient();
  const params = useSearchParams();
  const initialMode = (params.get("mode") as Mode) || "describe";
  const [mode, setMode] = useState<Mode>(initialMode === "visual" ? "visual" : initialMode);
  const [name, setName] = useState("");
  const [requirement, setRequirement] = useState("");

  const { data: templates } = useQuery({ queryKey: ["templates"], queryFn: api.templates });

  const create = useMutation({
    mutationFn: async () => {
      if (mode === "describe") {
        const derived = name || requirement.slice(0, 48).replace(/\.$/, "") || "New Project";
        const spec = await api.createProject({ name: derived, requirement });
        return { id: spec.id, next: `/projects/${spec.id}/architect?run=1` };
      }
      const spec = await api.createProject({ name: name || "Untitled Project" });
      return { id: spec.id, next: `/projects/${spec.id}/canvas` };
    },
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      router.push(r.next);
    },
  });

  const instantiate = useMutation({
    mutationFn: (key: string) => api.instantiateTemplate(key),
    onSuccess: (spec) => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      router.push(`/projects/${spec.id}/canvas`);
    },
  });

  const canCreate = mode === "describe" ? requirement.trim().length > 12 : name.trim().length > 0;

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl px-8 py-10">
        <div className="mb-1 flex items-center gap-2 text-sm text-accent">
          <Sparkles size={15} /> New project
        </div>
        <h1 className="text-2xl font-semibold tracking-tight">How do you want to begin?</h1>

        {/* Mode tabs */}
        <div className="mt-6 grid grid-cols-3 gap-2">
          <ModeTab active={mode === "describe"} onClick={() => setMode("describe")} icon={PencilLine} label="Describe" hint="Natural language" />
          <ModeTab active={mode === "template"} onClick={() => setMode("template")} icon={LayoutGrid} label="Template" hint="Start from a proven design" />
          <ModeTab active={mode === "visual"} onClick={() => setMode("visual")} icon={Square} label="Blank canvas" hint="Place concepts yourself" />
        </div>

        <div className="mt-6">
          {mode === "describe" && (
            <div className="card p-5 animate-fade-up">
              <label className="label">Project name (optional)</label>
              <input className="input mt-1.5" placeholder="e.g. Invoice Approval System" value={name} onChange={(e) => setName(e.target.value)} />
              <label className="label mt-4 block">Describe what you want to build</label>
              <textarea
                className="input mt-1.5 min-h-[140px] resize-y font-[inherit] leading-relaxed"
                placeholder="Describe the application, its inputs and outputs, any rules, approvals and integrations…"
                value={requirement}
                onChange={(e) => setRequirement(e.target.value)}
              />
              <div className="mt-3 flex flex-wrap gap-2">
                {EXAMPLES.map((ex, i) => (
                  <button key={i} onClick={() => setRequirement(ex)} className="chip text-left hover:border-accent/50 hover:text-fg">
                    Example {i + 1}
                  </button>
                ))}
              </div>
              <div className="mt-5 flex items-center justify-between">
                <p className="text-xs text-faint">The architect runs locally against Ollama. Nothing leaves your machine.</p>
                <button className="btn-primary text-sm disabled:opacity-40" disabled={!canCreate || create.isPending} onClick={() => create.mutate()}>
                  {create.isPending ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
                  Design the architecture
                </button>
              </div>
            </div>
          )}

          {mode === "visual" && (
            <div className="card p-5 animate-fade-up">
              <label className="label">Project name</label>
              <input className="input mt-1.5" placeholder="e.g. My Agentic App" value={name} onChange={(e) => setName(e.target.value)} />
              <div className="mt-5 flex justify-end">
                <button className="btn-primary text-sm disabled:opacity-40" disabled={!canCreate || create.isPending} onClick={() => create.mutate()}>
                  {create.isPending ? <Loader2 size={16} className="animate-spin" /> : <Square size={16} />}
                  Open blank canvas
                </button>
              </div>
            </div>
          )}

          {mode === "template" && (
            <div className="grid gap-3 sm:grid-cols-2 animate-fade-up">
              {templates?.map((t) => (
                <div key={t.key} className={clsx("card flex flex-col p-4", t.featured && "border-accent/40")}>
                  <div className="flex items-center justify-between">
                    <div className="text-sm font-semibold">{t.name}</div>
                    {t.featured && <span className="chip !py-0.5 text-[10px] text-accent">Featured</span>}
                  </div>
                  <p className="mt-1 flex-1 text-xs text-muted">{t.summary}</p>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {t.highlights.map((h) => (
                      <span key={h} className="chip !px-2 !py-0.5 text-[10px]">{h}</span>
                    ))}
                  </div>
                  <button
                    className="btn-outline mt-3 text-xs disabled:opacity-40"
                    disabled={instantiate.isPending}
                    onClick={() => instantiate.mutate(t.key)}
                  >
                    {instantiate.isPending && instantiate.variables === t.key ? (
                      <Loader2 size={14} className="animate-spin" />
                    ) : null}
                    Use this template
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function ModeTab({
  active,
  onClick,
  icon: Icon,
  label,
  hint,
}: {
  active: boolean;
  onClick: () => void;
  icon: LucideIcon;
  label: string;
  hint: string;
}) {
  return (
    <button
      onClick={onClick}
      className={clsx(
        "flex flex-col items-start gap-1 rounded-lg border p-3 text-left transition",
        active ? "border-accent/60 bg-accent/10" : "border-border bg-surface hover:bg-surface-2",
      )}
    >
      <Icon size={18} className={active ? "text-accent" : "text-muted"} />
      <div className="text-sm font-medium">{label}</div>
      <div className="text-[11px] text-faint">{hint}</div>
    </button>
  );
}

export default function NewProjectPage() {
  return (
    <Suspense fallback={null}>
      <NewProjectInner />
    </Suspense>
  );
}
