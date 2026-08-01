"use client";

import { useEffect, useState } from "react";
import { Trash2, X } from "lucide-react";
import { CONCEPTS } from "@/lib/concepts";
import { ConceptGlyph } from "@/components/ui/ConceptGlyph";
import { api } from "@/lib/api";
import type { ConceptBase, ConceptType, ProjectSpec } from "@/lib/types";

interface Props {
  spec: ProjectSpec;
  concept: ConceptBase | null;
  onClose: () => void;
  onChanged: () => void;
}

export function Inspector({ spec, concept, onClose, onChanged }: Props) {
  const [draft, setDraft] = useState<ConceptBase | null>(concept);

  useEffect(() => setDraft(concept), [concept]);

  if (!concept || !draft) {
    return (
      <aside className="flex w-[320px] shrink-0 flex-col border-l border-border bg-surface">
        <div className="flex h-full flex-col items-center justify-center px-6 text-center text-sm text-faint">
          <div className="mb-3 opacity-60">
            <ConceptGlyph type="worker" size={36} />
          </div>
          Select a concept to inspect and edit its definition.
        </div>
      </aside>
    );
  }

  const type = concept.type as ConceptType;
  const meta = CONCEPTS[type];

  const patch = (fields: Record<string, unknown>) => {
    setDraft({ ...draft, ...fields });
  };
  const commit = (fields: Record<string, unknown>) => {
    api.updateConcept(spec.id, concept.id, fields).then(onChanged).catch(() => {});
  };
  const remove = () => {
    api.deleteConcept(spec.id, concept.id).then(() => {
      onChanged();
      onClose();
    });
  };

  return (
    <aside className="flex w-[320px] shrink-0 flex-col border-l border-border bg-surface">
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <ConceptGlyph type={type} size={28} />
        <div className="min-w-0 flex-1">
          <div className="truncate text-sm font-semibold">{draft.display_name}</div>
          <div className="text-[11px] uppercase tracking-wide text-faint">{meta.label}</div>
        </div>
        <button onClick={onClose} className="btn-ghost h-7 w-7 !px-0">
          <X size={15} />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        <Field label="Display name">
          <input
            className="input"
            value={draft.display_name}
            onChange={(e) => patch({ display_name: e.target.value })}
            onBlur={(e) => commit({ display_name: e.target.value })}
          />
        </Field>

        <Field label="Description">
          <textarea
            className="input min-h-[64px] resize-y"
            value={draft.description}
            onChange={(e) => patch({ description: e.target.value })}
            onBlur={(e) => commit({ description: e.target.value })}
          />
        </Field>

        {type === "worker" && (
          <>
            <Field label="Worker type">
              <div className="flex gap-1.5">
                {(["ai", "deterministic", "hybrid"] as const).map((wt) => (
                  <button
                    key={wt}
                    onClick={() => commit({ worker_type: wt })}
                    className={`chip flex-1 justify-center capitalize ${draft.worker_type === wt ? "border-accent/60 text-accent" : ""}`}
                  >
                    {wt}
                  </button>
                ))}
              </div>
            </Field>
            <Field label="Responsibility">
              <textarea
                className="input min-h-[52px] resize-y"
                value={draft.responsibility ?? ""}
                onChange={(e) => patch({ responsibility: e.target.value })}
                onBlur={(e) => commit({ responsibility: e.target.value })}
              />
            </Field>
            <Field label="Goal">
              <textarea
                className="input min-h-[52px] resize-y"
                value={draft.goal ?? ""}
                onChange={(e) => patch({ goal: e.target.value })}
                onBlur={(e) => commit({ goal: e.target.value })}
              />
            </Field>
            {draft.brain?.model && (
              <Field label="Model (brain)">
                <div className="chip">{draft.brain.model}</div>
              </Field>
            )}
          </>
        )}

        {type === "skill" && (
          <>
            <Field label="Capability">
              <textarea
                className="input min-h-[52px] resize-y"
                value={draft.capability ?? ""}
                onChange={(e) => patch({ capability: e.target.value })}
                onBlur={(e) => commit({ capability: e.target.value })}
              />
            </Field>
            <Field label="Risk">
              <div className="flex gap-1.5">
                {(["low", "medium", "high"] as const).map((r) => (
                  <button
                    key={r}
                    onClick={() => commit({ risk: r, requires_approval: r === "high" ? true : draft.requires_approval })}
                    className={`chip flex-1 justify-center capitalize ${draft.risk === r ? (r === "high" ? "border-danger/60 text-danger" : "border-accent/60 text-accent") : ""}`}
                  >
                    {r}
                  </button>
                ))}
              </div>
            </Field>
            <Toggle
              label="Requires approval"
              checked={!!draft.requires_approval}
              onChange={(v) => commit({ requires_approval: v })}
            />
          </>
        )}

        {type === "rule" && (
          <Field label="Expression">
            <input
              className="input font-mono text-xs"
              value={draft.expression ?? ""}
              onChange={(e) => patch({ expression: e.target.value })}
              onBlur={(e) => commit({ expression: e.target.value })}
            />
          </Field>
        )}

        {type === "trigger" && (
          <Field label="Kind">
            <div className="chip capitalize">{(draft.kind ?? "manual").replace("-", " ")}</div>
          </Field>
        )}

        {type === "output" && (
          <Field label="Format">
            <div className="chip uppercase">{draft.format ?? "json"}</div>
          </Field>
        )}

        {type === "human" && draft.actions && (
          <Field label="Actions">
            <div className="flex flex-wrap gap-1.5">
              {draft.actions.map((a) => (
                <span key={a} className="chip capitalize">{a}</span>
              ))}
            </div>
          </Field>
        )}
      </div>

      <div className="border-t border-border p-3">
        <button onClick={remove} className="btn-ghost w-full text-sm text-danger hover:bg-danger/10">
          <Trash2 size={15} /> Remove concept
        </button>
      </div>
    </aside>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="label mb-1.5">{label}</div>
      {children}
    </div>
  );
}

function Toggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <button onClick={() => onChange(!checked)} className="flex w-full items-center justify-between text-sm">
      <span className="text-muted">{label}</span>
      <span className={`relative h-5 w-9 rounded-full transition ${checked ? "bg-accent" : "bg-surface-3"}`}>
        <span className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition ${checked ? "left-[18px]" : "left-0.5"}`} />
      </span>
    </button>
  );
}
