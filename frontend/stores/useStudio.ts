"use client";

import { create } from "zustand";
import type { FlatConcept, ProjectSpec } from "@/lib/types";
import { GROUP_TO_TYPE } from "@/lib/concepts";

interface StudioState {
  spec: ProjectSpec | null;
  selectedId: string | null;
  setSpec: (spec: ProjectSpec | null) => void;
  select: (id: string | null) => void;
  flatConcepts: () => FlatConcept[];
  selected: () => FlatConcept | null;
}

export function flatten(spec: ProjectSpec | null): FlatConcept[] {
  if (!spec) return [];
  const out: FlatConcept[] = [];
  for (const [group, items] of Object.entries(spec.concepts)) {
    const type = GROUP_TO_TYPE[group];
    if (!type) continue;
    for (const c of items) {
      out.push({ ...c, type, layout: spec.layout[c.id] ?? { x: 0, y: 0, collapsed: true } });
    }
  }
  return out;
}

export const useStudio = create<StudioState>((set, get) => ({
  spec: null,
  selectedId: null,
  setSpec: (spec) => set({ spec }),
  select: (id) => set({ selectedId: id }),
  flatConcepts: () => flatten(get().spec),
  selected: () => {
    const id = get().selectedId;
    if (!id) return null;
    return get().flatConcepts().find((c) => c.id === id) ?? null;
  },
}));
