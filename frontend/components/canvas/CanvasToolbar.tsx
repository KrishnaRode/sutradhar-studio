"use client";

import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { CheckCircle2, Loader2, Plus, Sparkles, Wand2 } from "lucide-react";
import { api } from "@/lib/api";
import { CONCEPT_ORDER, CONCEPTS } from "@/lib/concepts";
import { ConceptGlyph } from "@/components/ui/ConceptGlyph";
import type { ProjectSpec } from "@/lib/types";

export function CanvasToolbar({ spec, onChanged }: { spec: ProjectSpec; onChanged: () => void }) {
  const [adding, setAdding] = useState(false);
  const [instruction, setInstruction] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  const addConcept = async (type: string) => {
    const n = spec.concepts[`${type}s`]?.length ?? spec.concepts[type]?.length ?? 0;
    await api.addConcept(spec.id, type, `${type}_${n + 1}`);
    setAdding(false);
    onChanged();
  };

  const run = async (key: string, fn: () => Promise<unknown>) => {
    setBusy(key);
    try {
      await fn();
      onChanged();
    } finally {
      setBusy(null);
    }
  };

  const modify = async () => {
    if (!instruction.trim()) return;
    await run("modify", () => api.modify(spec.id, instruction));
    setInstruction("");
  };

  return (
    <div className="pointer-events-none absolute inset-x-0 top-0 z-10 flex flex-col gap-2 p-3">
      <div className="pointer-events-auto flex items-center gap-2">
        <div className="relative">
          <button className="btn-outline bg-surface text-sm shadow-e2" onClick={() => setAdding((a) => !a)}>
            <Plus size={15} /> Add concept
          </button>
          <AnimatePresence>
            {adding && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="glass absolute mt-1.5 w-52 overflow-hidden rounded-lg p-1 shadow-e3"
              >
                {CONCEPT_ORDER.map((t) => (
                  <button
                    key={t}
                    onClick={() => addConcept(t)}
                    className="flex w-full items-center gap-2.5 rounded-md px-2 py-1.5 text-left text-sm hover:bg-surface-2"
                  >
                    <ConceptGlyph type={t} size={22} />
                    <span className="flex-1">{CONCEPTS[t].label}</span>
                    <span className="text-[10px] text-faint">{CONCEPTS[t].blurb}</span>
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <button
          className="btn-outline bg-surface text-sm shadow-e2"
          onClick={() => run("layout", () => api.autoLayout(spec.id))}
          disabled={busy === "layout"}
        >
          {busy === "layout" ? <Loader2 size={15} className="animate-spin" /> : <Wand2 size={15} />} Auto-layout
        </button>

        <button
          className="btn-outline bg-surface text-sm shadow-e2"
          onClick={() => run("validate", () => api.validate(spec.id))}
          disabled={busy === "validate"}
        >
          {busy === "validate" ? <Loader2 size={15} className="animate-spin" /> : <CheckCircle2 size={15} />} Validate
        </button>
      </div>

      {/* NL modify */}
      <div className="pointer-events-auto flex w-full max-w-md items-center gap-2 rounded-lg border border-border bg-surface/90 px-3 py-1.5 shadow-e2 backdrop-blur">
        <Sparkles size={15} className="shrink-0 text-accent" />
        <input
          className="w-full bg-transparent text-sm outline-none placeholder:text-faint"
          placeholder="Modify in words — e.g. add a human approval before the ERP update"
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && modify()}
        />
        {busy === "modify" ? (
          <Loader2 size={15} className="animate-spin text-accent" />
        ) : (
          <button onClick={modify} className="text-xs font-medium text-accent hover:underline" disabled={!instruction.trim()}>
            Apply
          </button>
        )}
      </div>
    </div>
  );
}
