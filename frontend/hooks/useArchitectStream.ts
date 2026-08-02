"use client";

import { useCallback, useRef, useState } from "react";
import { architectStreamUrl } from "@/lib/api";

export interface StageState {
  key: string;
  label: string;
  status: "pending" | "running" | "done";
  insight?: string;
  ms?: number;
}

export interface ConceptEvent {
  concept_type: string;
  names: string[];
}

export interface FitAdvisory {
  fit: string; // good | marginal | poor
  reason: string;
  recommendation: string;
}

export interface ArchitectState {
  running: boolean;
  stages: StageState[];
  concepts: ConceptEvent[];
  model?: string;
  fit?: FitAdvisory;
  startedAt?: number; // epoch ms when the run began (server clock)
  endedAt?: number; // epoch ms when it finished
  error?: { message: string; hint?: string };
  done?: { status: string; concepts: number; framework: string };
}

const EMPTY: ArchitectState = { running: false, stages: [], concepts: [] };

export function useArchitectStream(projectId: string) {
  const [state, setState] = useState<ArchitectState>(EMPTY);
  const esRef = useRef<EventSource | null>(null);

  const start = useCallback((restart = false) => {
    esRef.current?.close();
    setState({ running: true, stages: [], concepts: [] });
    const es = new EventSource(architectStreamUrl(projectId, restart));
    esRef.current = es;

    es.addEventListener("open", (e) => {
      // The native EventSource "open" event has no data — ignore it; only our
      // server-sent "open" (with a stages payload) should be processed.
      const raw = (e as MessageEvent).data;
      if (!raw) return;
      const d = JSON.parse(raw);
      setState((s) => ({
        ...s,
        stages: d.stages.map((st: { key: string; label: string }) => ({ ...st, status: "pending" as const })),
      }));
    });
    es.addEventListener("job", (e) => {
      const raw = (e as MessageEvent).data;
      if (!raw) return;
      const d = JSON.parse(raw);
      // Server clock start — accurate even when reattaching to an in-progress run.
      const startedAt = d.started_at ? Math.round(d.started_at * 1000) : Date.now();
      setState((s) => ({ ...s, model: d.model, startedAt, endedAt: undefined }));
    });
    es.addEventListener("stage", (e) => {
      const d = JSON.parse((e as MessageEvent).data);
      setState((s) => {
        const stages = s.stages.map((st) =>
          st.key === d.stage ? { ...st, status: "done" as const, insight: d.insight } : st,
        );
        // mark the next pending stage as running
        const nextIdx = stages.findIndex((st) => st.status === "pending");
        if (nextIdx >= 0) stages[nextIdx] = { ...stages[nextIdx], status: "running" };
        return { ...s, stages };
      });
    });
    es.addEventListener("fit", (e) => {
      const raw = (e as MessageEvent).data;
      if (!raw) return;
      const d = JSON.parse(raw);
      setState((s) => ({ ...s, fit: { fit: d.fit, reason: d.reason, recommendation: d.recommendation } }));
    });
    es.addEventListener("concept", (e) => {
      const d = JSON.parse((e as MessageEvent).data);
      setState((s) => ({ ...s, concepts: [...s.concepts, { concept_type: d.concept_type, names: d.names }] }));
    });
    es.addEventListener("done", (e) => {
      const raw = (e as MessageEvent).data;
      if (!raw) return;
      const d = JSON.parse(raw);
      setState((s) => ({ ...s, running: false, done: d, endedAt: Date.now() }));
      es.close();
    });
    es.addEventListener("error", (e) => {
      const msg = (e as MessageEvent).data;
      if (msg) {
        try {
          const d = JSON.parse(msg);
          setState((s) => ({ ...s, running: false, endedAt: Date.now(), error: { message: d.message, hint: d.hint } }));
        } catch {
          setState((s) => ({ ...s, running: false, endedAt: Date.now(), error: { message: "Stream error" } }));
        }
      } else if (esRef.current?.readyState === EventSource.CLOSED) {
        setState((s) => (s.done ? s : { ...s, running: false }));
      }
      es.close();
    });
    // Mark first stage running immediately for perceived responsiveness.
    setTimeout(() => {
      setState((s) => {
        if (s.stages.length && s.stages[0].status === "pending") {
          const stages = [...s.stages];
          stages[0] = { ...stages[0], status: "running" };
          return { ...s, stages };
        }
        return s;
      });
    }, 50);
  }, [projectId]);

  const stop = useCallback(() => {
    esRef.current?.close();
    setState((s) => ({ ...s, running: false }));
  }, []);

  return { state, start, stop };
}
