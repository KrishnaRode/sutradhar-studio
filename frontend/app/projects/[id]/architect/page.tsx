"use client";

import { Suspense, useEffect } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ArrowRight, Check, Lightbulb, Loader2, Sparkles, RefreshCw } from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";
import { CONCEPTS, GROUP_TO_TYPE } from "@/lib/concepts";
import { ConceptGlyph } from "@/components/ui/ConceptGlyph";
import { useArchitectStream } from "@/hooks/useArchitectStream";
import { Clarifications } from "@/components/architect/Clarifications";
import { ElapsedTimer } from "@/components/architect/ElapsedTimer";
import type { ConceptType } from "@/lib/types";

function ArchitectInner() {
  const { id } = useParams<{ id: string }>();
  const params = useSearchParams();
  const qc = useQueryClient();
  const { state, start } = useArchitectStream(id);
  const { data: spec } = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });

  useEffect(() => {
    // Auto-run when arriving with ?run=1, or reattach if a run is already in progress
    // (reload-safe — the backend tails the existing run instead of restarting).
    if (params.get("run") === "1") {
      start();
      return;
    }
    api.architectStatus(id).then((s) => {
      if (s.running) start();
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (state.done) qc.invalidateQueries({ queryKey: ["project", id] });
  }, [state.done, id, qc]);

  const req = spec?.requirement;
  const stageIndex = state.stages.findIndex((s) => s.status === "running");
  const runningStage = stageIndex >= 0 ? state.stages[stageIndex] : null;
  const advisory = state.fit ?? (spec?.fit as { fit: string; reason: string; recommendation: string } | undefined);

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto grid max-w-6xl gap-6 px-8 py-8 lg:grid-cols-[1fr_360px]">
        {/* Left: stages + concepts */}
        <div className="min-w-0">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2 text-sm text-accent">
                <Sparkles size={15} /> Solution Architect
              </div>
              <h1 className="mt-0.5 text-lg font-semibold">
                {state.running ? "Designing your architecture…" : "Architecture"}
              </h1>
              {state.running && runningStage && (
                <div className="mt-0.5 text-xs text-muted">
                  {runningStage.label} · stage {stageIndex + 1} of {state.stages.length}
                </div>
              )}
            </div>
            <div className="flex items-center gap-2">
              <ElapsedTimer startedAt={state.startedAt} endedAt={state.endedAt} running={state.running} />
              {state.model && <span className="chip">{state.model}</span>}
              <button className="btn-outline text-sm disabled:opacity-40" disabled={state.running} onClick={() => start(true)}>
                <RefreshCw size={14} className={state.running ? "animate-spin" : ""} /> Re-run
              </button>
            </div>
          </div>

          {state.error && (
            <div className="mb-4 flex items-start gap-3 rounded-lg border border-danger/30 bg-danger/10 p-4 text-sm">
              <AlertTriangle size={18} className="mt-0.5 shrink-0 text-danger" />
              <div>
                <div className="font-medium text-danger">{state.error.message}</div>
                {state.error.hint && <div className="mt-1 text-muted">{state.error.hint}</div>}
              </div>
            </div>
          )}

          {/* Fit advisory — flag when an agentic workflow is overkill for this idea. */}
          {advisory && advisory.fit !== "good" && (
            <div
              className={clsx(
                "mb-4 flex items-start gap-3 rounded-lg border p-4 text-sm",
                advisory.fit === "poor" ? "border-warn/40 bg-warn/10" : "border-knowledge/30 bg-knowledge/10",
              )}
            >
              <Lightbulb size={18} className={clsx("mt-0.5 shrink-0", advisory.fit === "poor" ? "text-warn" : "text-knowledge")} />
              <div>
                <div className="font-medium">
                  {advisory.fit === "poor" ? "An agentic workflow may be overkill here" : "This is a simple app — kept minimal"}
                </div>
                <div className="mt-0.5 text-muted">{advisory.reason}</div>
                {advisory.recommendation && (
                  <div className="mt-1.5 text-muted"><span className="text-fg">Suggestion:</span> {advisory.recommendation}</div>
                )}
              </div>
            </div>
          )}

          {/* Connecting — running but no stages received yet */}
          {state.running && state.stages.length === 0 && !state.error && (
            <div className="card mb-4 flex items-center gap-3 p-4 text-sm text-muted">
              <Loader2 size={16} className="animate-spin text-accent" />
              Connecting to the local model and preparing the pipeline…
            </div>
          )}

          {/* Stages */}
          {state.stages.length > 0 && (
            <div className="card mb-4 divide-y divide-border">
              {state.stages.map((st) => (
                <div key={st.key} className="flex items-start gap-3 px-4 py-3">
                  <StageIcon status={st.status} />
                  <div className="min-w-0 flex-1">
                    <div className={clsx("text-sm", st.status === "pending" ? "text-faint" : "text-fg")}>
                      {st.label}
                    </div>
                    <AnimatePresence>
                      {st.insight && (
                        <motion.div
                          initial={{ opacity: 0, height: 0 }}
                          animate={{ opacity: 1, height: "auto" }}
                          className="mt-0.5 text-xs text-muted"
                        >
                          {st.insight}
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Concepts appearing */}
          {state.concepts.length > 0 && (
            <div className="card p-4">
              <div className="mb-3 text-xs font-medium uppercase tracking-wide text-faint">
                Assembled concepts
              </div>
              <div className="flex flex-col gap-2">
                {state.concepts.map((c, i) => {
                  const type = (GROUP_TO_TYPE[c.concept_type + "s"] ?? c.concept_type) as ConceptType;
                  const meta = CONCEPTS[type as ConceptType];
                  return (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      className="flex items-center gap-3"
                    >
                      {meta && <ConceptGlyph type={type as ConceptType} size={26} />}
                      <div className="text-xs">
                        <span className="font-medium">{meta?.label ?? c.concept_type}</span>
                        <span className="text-muted"> · {c.names.join(", ")}</span>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Done summary */}
          {(state.done || (spec && spec.concepts && !state.running && countConcepts(spec) > 0)) && (
            <div className="mt-4 flex items-center justify-between rounded-lg border border-accent/30 bg-accent/5 p-4">
              <div className="text-sm">
                <div className="font-medium">Architecture ready</div>
                <div className="text-muted">
                  {spec ? countConcepts(spec) : state.done?.concepts} concepts ·{" "}
                  {spec?.technology.framework ?? state.done?.framework} · validation{" "}
                  <span className={validationColor(spec?.validation.status)}>{spec?.validation.status}</span>
                </div>
              </div>
              <Link href={`/projects/${id}/canvas`} className="btn-primary text-sm">
                Open canvas <ArrowRight size={15} />
              </Link>
            </div>
          )}

          {!state.running && state.stages.length === 0 && !spec?.requirement.goal && (
            <div className="card flex flex-col items-center gap-3 p-8 text-center">
              <ConceptGlyph type="worker" size={40} />
              <div className="text-sm font-medium">Ready to design</div>
              <p className="max-w-sm text-xs text-muted">
                Run the architect to turn this project&apos;s requirement into a visual architecture.
              </p>
              <button className="btn-primary text-sm" onClick={() => start()}>
                <Sparkles size={15} /> Run the architect
              </button>
            </div>
          )}
        </div>

        {/* Right: requirement + decisions + clarifications */}
        <div className="space-y-4">
          {req?.goal && (
            <div className="card p-4">
              <div className="label mb-2">Requirement</div>
              <p className="text-sm">{req.goal}</p>
              <div className="mt-3 space-y-2 text-xs">
                <Facts label="Inputs" items={req.inputs} />
                <Facts label="Outputs" items={req.outputs} />
                <Facts label="Rules" items={req.business_rules} />
                <Facts label="Approvals" items={req.human_approvals} />
              </div>
            </div>
          )}

          <Clarifications projectId={id} />

          {spec && spec.decisions.length > 0 && (
            <div className="card p-4">
              <div className="label mb-2">Why it&apos;s built this way</div>
              <div className="space-y-2.5">
                {spec.decisions.slice(0, 6).map((d, i) => (
                  <div key={i} className="text-xs">
                    <div className="font-medium text-fg">{d.topic}: {d.decision}</div>
                    <div className="text-muted">{d.reason}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StageIcon({ status }: { status: string }) {
  if (status === "done")
    return (
      <span className="mt-0.5 flex h-5 w-5 items-center justify-center rounded-full bg-accent/20 text-accent">
        <Check size={13} />
      </span>
    );
  if (status === "running")
    return (
      <span className="mt-0.5 flex h-5 w-5 items-center justify-center text-accent">
        <Loader2 size={15} className="animate-spin" />
      </span>
    );
  return <span className="mt-1 h-5 w-5 rounded-full border border-border" />;
}

function Facts({ label, items }: { label: string; items?: string[] }) {
  if (!items || items.length === 0) return null;
  return (
    <div>
      <span className="text-faint">{label}: </span>
      <span className="text-muted">{items.join(", ")}</span>
    </div>
  );
}

function countConcepts(spec: { concepts: Record<string, unknown[]> }) {
  return Object.entries(spec.concepts)
    .filter(([k]) => GROUP_TO_TYPE[k])
    .reduce((n, [, v]) => n + (Array.isArray(v) ? v.length : 0), 0);
}

function validationColor(status?: string) {
  return status === "ok" ? "text-ok" : status === "warnings" ? "text-warn" : status === "errors" ? "text-danger" : "text-faint";
}

export default function ArchitectPage() {
  return (
    <Suspense fallback={null}>
      <ArchitectInner />
    </Suspense>
  );
}
