"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { flatten } from "@/stores/useStudio";
import { FlowCanvas } from "@/components/canvas/FlowCanvas";
import { CanvasToolbar } from "@/components/canvas/CanvasToolbar";
import { Inspector } from "@/components/canvas/Inspector";
import { ValidationDock } from "@/components/canvas/ValidationDock";
import { ConceptGlyph } from "@/components/ui/ConceptGlyph";

export default function CanvasPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { data: spec, isLoading } = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });

  const refresh = () => qc.invalidateQueries({ queryKey: ["project", id] });

  if (isLoading || !spec) {
    return <div className="grid-bg h-full w-full animate-pulse-soft" />;
  }

  const concepts = flatten(spec);
  const selected = concepts.find((c) => c.id === selectedId) ?? null;

  return (
    <div className="flex h-full">
      <div className="relative min-w-0 flex-1">
        {concepts.length === 0 ? (
          <div className="grid-bg flex h-full flex-col items-center justify-center gap-4 text-center">
            <div className="flex gap-2 opacity-80">
              {(["trigger", "worker", "rule", "human", "output"] as const).map((t) => (
                <ConceptGlyph key={t} type={t} size={34} />
              ))}
            </div>
            <div>
              <div className="text-base font-semibold">This canvas is empty</div>
              <p className="mt-1 max-w-sm text-sm text-muted">
                Let the architect design it from your requirement, or add concepts manually with the toolbar.
              </p>
            </div>
            <div className="flex gap-2">
              <Link href={`/projects/${id}/architect?run=1`} className="btn-primary text-sm">
                <Sparkles size={15} /> Run the architect
              </Link>
            </div>
            <div className="pointer-events-none absolute inset-0">
              <CanvasToolbar spec={spec} onChanged={refresh} />
            </div>
          </div>
        ) : (
          <>
            <CanvasToolbar spec={spec} onChanged={refresh} />
            <FlowCanvas spec={spec} selectedId={selectedId} onSelect={setSelectedId} onChanged={refresh} />
            <ValidationDock spec={spec} onSelect={setSelectedId} />
          </>
        )}
      </div>
      <Inspector spec={spec} concept={selected} onClose={() => setSelectedId(null)} onChanged={refresh} />
    </div>
  );
}
