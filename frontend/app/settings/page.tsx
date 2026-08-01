"use client";

import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { Cpu, Palette, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { useTheme } from "@/stores/useTheme";

const TASK_LABELS: Record<string, string> = {
  fast_chat: "Fast chat / clarifications",
  structured_extraction: "Requirement extraction",
  architecture_planning: "Architecture planning",
  code_generation: "Code generation",
  code_repair: "Code repair",
  evaluation: "Evaluation",
  summarization: "Summarization",
};

export default function SettingsPage() {
  const qc = useQueryClient();
  const theme = useTheme((s) => s.theme);
  const setTheme = useTheme((s) => s.set);
  const { data: router } = useQuery({ queryKey: ["router"], queryFn: api.router });
  const { data: status } = useQuery({ queryKey: ["ollama-status"], queryFn: api.ollamaStatus });
  const { data: hw } = useQuery({ queryKey: ["hardware"], queryFn: api.hardware });
  const { data: settings } = useQuery({ queryKey: ["settings"], queryFn: api.getSettings });

  const overrides = (settings?.model_overrides ?? {}) as Record<string, string>;
  const installed = status?.models.map((m) => m.name) ?? [];

  const setOverride = useMutation({
    mutationFn: (payload: Record<string, string>) =>
      api.updateSettings({ model_overrides: payload }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["settings"] });
      qc.invalidateQueries({ queryKey: ["router"] });
    },
  });

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl px-8 py-10">
        <h1 className="text-xl font-semibold tracking-tight">Settings</h1>
        <p className="text-sm text-muted">Local runtime, model routing, appearance and privacy.</p>

        {/* Models */}
        <section className="card mt-6 p-5">
          <div className="mb-4 flex items-center gap-2 text-sm font-medium">
            <Cpu size={15} className="text-accent" /> Model routing
          </div>
          {hw && (
            <p className="mb-3 text-xs text-muted">
              Detected {hw.total_ram_gb} GB RAM · <span className="capitalize">{hw.profile}</span> profile · suggested {hw.suggested_tier}.
            </p>
          )}
          <div className="space-y-2">
            {router?.table.map((row) => (
              <div key={row.task} className="flex items-center justify-between gap-3 text-sm">
                <span className="text-muted">{TASK_LABELS[row.task] ?? row.task}</span>
                <select
                  className="input max-w-[240px] py-1.5"
                  value={overrides[row.task] ?? row.model ?? ""}
                  onChange={(e) => setOverride.mutate({ ...overrides, [row.task]: e.target.value })}
                >
                  {row.model && !installed.includes(row.model) && <option value={row.model}>{row.model}</option>}
                  {installed.map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                  {installed.length === 0 && <option value="">no models installed</option>}
                </select>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-faint">
            Auto-selected from installed models. Overrides are saved per task category.
          </p>
        </section>

        {/* Appearance */}
        <section className="card mt-4 p-5">
          <div className="mb-4 flex items-center gap-2 text-sm font-medium">
            <Palette size={15} className="text-accent" /> Appearance
          </div>
          <div className="flex gap-2">
            {(["dark", "light", "system"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTheme(t)}
                className={`chip flex-1 justify-center capitalize ${theme === t ? "border-accent/60 text-accent" : ""}`}
              >
                {t}
              </button>
            ))}
          </div>
        </section>

        {/* Privacy */}
        <section className="card mt-4 p-5">
          <div className="mb-3 flex items-center gap-2 text-sm font-medium">
            <ShieldCheck size={15} className="text-accent" /> Privacy
          </div>
          <ul className="space-y-1.5 text-sm text-muted">
            <li>· Model provider: <span className="text-fg">Ollama (local)</span></li>
            <li>· Data leaving this machine: <span className="text-ok">none by default</span></li>
            <li>· Telemetry: <span className="text-ok">off</span></li>
            <li>· Project data stored under <code className="font-mono text-xs">~/.sutradhar</code></li>
          </ul>
        </section>
      </div>
    </div>
  );
}
