"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import clsx from "clsx";
import { AlertTriangle, Brain, Cpu, Database, ShieldAlert, Wrench } from "lucide-react";
import { CONCEPTS, WORKER_TYPE_META } from "@/lib/concepts";
import type { ConceptBase, ConceptType } from "@/lib/types";

export interface ConceptNodeData {
  concept: ConceptBase;
  selected?: boolean;
  hasIssue?: boolean;
  execStatus?: string;
  [key: string]: unknown;
}

const EXEC_STYLE: Record<string, { ring: string; label: string; color: string }> = {
  running: { ring: "var(--accent)", label: "Running", color: "text-accent" },
  done: { ring: "var(--s-ok)", label: "Done", color: "text-ok" },
  failed: { ring: "var(--s-danger)", label: "Failed", color: "text-danger" },
  waiting: { ring: "var(--c-human)", label: "Awaiting human", color: "text-human" },
  skipped: { ring: "var(--faint)", label: "Skipped", color: "text-faint" },
};

function ConceptNodeInner({ data, selected }: NodeProps) {
  const { concept, hasIssue, execStatus } = data as ConceptNodeData;
  const type = concept.type as ConceptType;
  const meta = CONCEPTS[type];
  const Icon = meta.icon;
  const color = `rgb(var(--c-${meta.color}))`;
  const exec = execStatus ? EXEC_STYLE[execStatus] : null;

  const wt = concept.worker_type ? WORKER_TYPE_META[concept.worker_type] : null;
  const skillCount = concept.skills?.length ?? 0;
  const knCount = concept.knowledge?.length ?? 0;

  return (
    <div
      className={clsx(
        "group relative w-[210px] rounded-xl border bg-surface shadow-e1 transition",
        selected ? "border-accent shadow-glow" : "border-border hover:border-border-strong",
        execStatus === "skipped" && "opacity-45",
      )}
      style={{
        borderLeft: `3px solid ${color}`,
        boxShadow: exec ? `0 0 0 2px rgb(${exec.ring} / 0.55)` : undefined,
      }}
    >
      {exec && (
        <div className={clsx("absolute -top-2.5 right-2 flex items-center gap-1 rounded-full border border-border bg-surface px-1.5 py-0.5 text-[9px] font-medium", exec.color)}>
          {execStatus === "running" && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" />}
          {exec.label}
        </div>
      )}
      <Handle type="target" position={Position.Left} className="!h-2 !w-2 !border-2 !border-surface !bg-border-strong" />
      <Handle type="source" position={Position.Right} className="!h-2 !w-2 !border-2 !border-surface !bg-border-strong" />

      <div className="flex items-start gap-2.5 p-3">
        <div
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border"
          style={{ background: `rgb(var(--c-${meta.color}) / 0.14)`, borderColor: `rgb(var(--c-${meta.color}) / 0.45)`, color }}
        >
          <Icon size={16} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1">
            <span className="truncate text-[13px] font-semibold leading-tight">{concept.display_name}</span>
            {hasIssue && <AlertTriangle size={12} className="shrink-0 text-warn" />}
          </div>
          <div className="mt-0.5 flex items-center gap-1 text-[10px] uppercase tracking-wide text-faint">
            <span>{meta.label}</span>
            {wt && (
              <span className="inline-flex items-center gap-0.5 rounded-sm px-1 py-px" style={{ color, background: `rgb(var(--c-${meta.color}) / 0.12)` }}>
                <wt.icon size={9} /> {wt.label}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* badges row */}
      {(skillCount > 0 || knCount > 0 || concept.risk === "high" || concept.brain?.model || concept.kind || concept.format) && (
        <div className="flex flex-wrap items-center gap-1 border-t border-border/70 px-3 py-1.5 text-[10px] text-muted">
          {concept.brain?.model && (
            <span className="inline-flex items-center gap-0.5"><Brain size={10} /> {shortModel(concept.brain.model)}</span>
          )}
          {type === "worker" && concept.worker_type === "deterministic" && (
            <span className="inline-flex items-center gap-0.5"><Cpu size={10} /> code</span>
          )}
          {skillCount > 0 && <span className="inline-flex items-center gap-0.5"><Wrench size={10} /> {skillCount}</span>}
          {knCount > 0 && <span className="inline-flex items-center gap-0.5"><Database size={10} /> {knCount}</span>}
          {concept.risk === "high" && (
            <span className="inline-flex items-center gap-0.5 text-danger"><ShieldAlert size={10} /> high-risk</span>
          )}
          {concept.requires_approval && <span className="text-human">approval</span>}
          {concept.kind && <span className="capitalize">{concept.kind.replace("-", " ")}</span>}
          {type === "output" && concept.format && <span className="uppercase">{concept.format}</span>}
        </div>
      )}
    </div>
  );
}

function shortModel(m: string) {
  return m.split(":")[0].replace("-instruct", "");
}

export const ConceptNode = memo(ConceptNodeInner);
