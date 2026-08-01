"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Layers, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { CONCEPT_ORDER, CONCEPTS, GROUP_TO_TYPE } from "@/lib/concepts";
import { ConceptGlyph } from "@/components/ui/ConceptGlyph";
import { FlowCanvas } from "@/components/canvas/FlowCanvas";
import type { ConceptType } from "@/lib/types";

export default function PresentPage() {
  const { id } = useParams<{ id: string }>();
  const { data: spec } = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });
  const [collapsed, setCollapsed] = useState(false);

  if (!spec) return <div className="grid-bg h-full animate-pulse-soft" />;

  const counts: Record<string, number> = {};
  for (const [group, items] of Object.entries(spec.concepts)) {
    const t = GROUP_TO_TYPE[group];
    if (t) counts[t] = (items as unknown[]).length;
  }
  const total = Object.values(counts).reduce((a, b) => a + b, 0);

  return (
    <div className="relative h-full">
      <FlowCanvas spec={spec} selectedId={null} onSelect={() => {}} onChanged={() => {}} />

      {/* Title card */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="pointer-events-none absolute left-6 top-6 max-w-md"
      >
        <div className="glass pointer-events-auto rounded-2xl p-6 shadow-e3">
          <div className="mb-1 flex items-center gap-2 text-sm text-accent">
            <Sparkles size={15} /> {spec.technology.framework}
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">{spec.meta.name}</h1>
          <p className="mt-1.5 text-sm text-muted">{spec.meta.tagline || spec.meta.description}</p>

          <div className="mt-4 flex flex-wrap gap-1.5">
            {spec.technology.stack.map((t) => (
              <span key={t} className="chip !py-0.5 text-[11px]">{t}</span>
            ))}
          </div>

          <button
            onClick={() => setCollapsed((c) => !c)}
            className="mt-4 flex items-center gap-1.5 text-xs text-accent hover:underline"
          >
            <Layers size={13} /> {collapsed ? "Show" : "Hide"} details
          </button>

          {!collapsed && (
            <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}>
              <div className="mt-4 grid grid-cols-2 gap-2">
                {CONCEPT_ORDER.filter((t) => counts[t]).map((t) => (
                  <div key={t} className="flex items-center gap-2">
                    <ConceptGlyph type={t as ConceptType} size={26} />
                    <div className="text-xs">
                      <span className="font-semibold">{counts[t]}</span>{" "}
                      <span className="text-muted">{CONCEPTS[t as ConceptType].plural}</span>
                    </div>
                  </div>
                ))}
              </div>

              {spec.decisions.length > 0 && (
                <div className="mt-4 border-t border-border pt-3">
                  <div className="label mb-2">Key decisions</div>
                  <div className="space-y-2">
                    {spec.decisions.slice(0, 3).map((d, i) => (
                      <div key={i} className="text-xs">
                        <span className="font-medium">{d.topic}:</span>{" "}
                        <span className="text-muted">{d.decision}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </div>
      </motion.div>

      {/* Footer count */}
      <div className="pointer-events-none absolute bottom-6 right-6">
        <div className="glass rounded-full px-4 py-2 text-xs text-muted shadow-e2">
          {total} concepts · validation{" "}
          <span className={spec.validation.status === "ok" ? "text-ok" : "text-warn"}>{spec.validation.status}</span>
        </div>
      </div>
    </div>
  );
}
