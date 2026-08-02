"use client";

import { useCallback, useRef, useState } from "react";
import { runStreamUrl } from "@/lib/api";

export interface RunEvent {
  seq?: number;
  type: string;
  concept_id?: string | null;
  label?: string;
  payload?: Record<string, unknown>;
}

export interface WrittenFile {
  path: string;
  bytes: number;
  format: string;
}

export interface RunState {
  runId: string | null;
  status: "idle" | "running" | "waiting_human" | "completed" | "failed";
  nodeStatus: Record<string, string>;
  events: RunEvent[];
  awaitingHuman: { conceptId: string; label: string; actions: string[] } | null;
  tokens: number;
  files: WrittenFile[];
  error?: string;
}

const EMPTY: RunState = {
  runId: null,
  status: "idle",
  nodeStatus: {},
  events: [],
  awaitingHuman: null,
  tokens: 0,
  files: [],
};

const EVENT_TYPES = [
  "open", "node_started", "node_completed", "node_failed", "node_skipped",
  "skill_called", "knowledge_retrieved", "model_requested", "output_validated",
  "rule_unresolved", "human_requested", "human_resolved", "file_written",
  "run_completed", "run_failed",
];

export function useRunStream(projectId: string) {
  const [state, setState] = useState<RunState>(EMPTY);
  const esRef = useRef<EventSource | null>(null);

  const apply = useCallback((ev: RunEvent) => {
    setState((s) => {
      const nodeStatus = { ...s.nodeStatus };
      const next: Partial<RunState> = {};
      const cid = ev.concept_id ?? undefined;
      switch (ev.type) {
        case "node_started":
          if (cid) nodeStatus[cid] = "running";
          break;
        case "node_completed":
        case "output_validated":
          if (cid && nodeStatus[cid] !== "waiting") nodeStatus[cid] = "done";
          break;
        case "node_failed":
          if (cid) nodeStatus[cid] = "failed";
          break;
        case "human_requested":
          if (cid) nodeStatus[cid] = "waiting";
          next.status = "waiting_human";
          next.awaitingHuman = {
            conceptId: cid!,
            label: ev.label ?? "Human approval",
            actions: (ev.payload?.actions as string[]) ?? ["approve", "reject"],
          };
          break;
        case "human_resolved":
          if (cid) nodeStatus[cid] = "done";
          next.awaitingHuman = null;
          next.status = "running";
          break;
        case "file_written":
          next.files = [...s.files, { path: ev.payload?.path as string, bytes: ev.payload?.bytes as number, format: ev.payload?.format as string }];
          break;
        case "run_completed":
          next.status = "completed";
          next.tokens = (ev.payload?.tokens as number) ?? s.tokens;
          if (Array.isArray(ev.payload?.files) && (ev.payload?.files as unknown[]).length) {
            next.files = ev.payload?.files as WrittenFile[];
          }
          break;
        case "run_failed":
          next.status = "failed";
          next.error = ev.label || "Run failed";
          break;
      }
      const events = ev.type === "open" ? s.events : [...s.events, ev];
      return { ...s, ...next, nodeStatus, events };
    });
  }, []);

  const openStream = useCallback(
    (runId: string) => {
      esRef.current?.close();
      const es = new EventSource(runStreamUrl(runId));
      esRef.current = es;
      for (const t of EVENT_TYPES) {
        es.addEventListener(t, (e) => {
          // Native EventSource "open"/"error" events carry no data — skip them.
          const raw = (e as MessageEvent).data;
          if (!raw) return;
          apply({ type: t, ...JSON.parse(raw) });
        });
      }
      es.addEventListener("run_completed", () => es.close());
      es.addEventListener("run_failed", () => es.close());
      es.addEventListener("human_requested", () => es.close());
      es.onerror = () => es.close();
    },
    [apply],
  );

  const start = useCallback(
    async (mode: string, input: Record<string, unknown>) => {
      setState({ ...EMPTY, status: "running" });
      const res = await fetch(`/api/projects/${projectId}/runs`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ mode, input }),
      });
      const { run_id } = await res.json();
      setState((s) => ({ ...s, runId: run_id }));
      openStream(run_id);
    },
    [projectId, openStream],
  );

  const resume = useCallback(
    async (decision: string) => {
      if (!state.runId) return;
      setState((s) => ({ ...s, status: "running", awaitingHuman: null }));
      await fetch(`/api/runs/${state.runId}/resume`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ decision }),
      });
      openStream(state.runId);
    },
    [state.runId, openStream],
  );

  return { state, start, resume };
}
