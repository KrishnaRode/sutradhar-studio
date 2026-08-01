"use client";

import { useCallback, useEffect, useMemo, useRef } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  type Edge,
  MarkerType,
  MiniMap,
  type Node,
  type NodeChange,
  ReactFlow,
  ReactFlowProvider,
  useEdgesState,
  useNodesState,
  type Connection as RFConnection,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { api } from "@/lib/api";
import { CONCEPTS } from "@/lib/concepts";
import type { ConnectionKind, ProjectSpec } from "@/lib/types";
import { flatten } from "@/stores/useStudio";
import { ConceptNode } from "./ConceptNode";

const nodeTypes = { concept: ConceptNode };

const EDGE_STYLE: Record<ConnectionKind, { stroke: string; dash?: string; label: string }> = {
  flow: { stroke: "rgb(var(--border-strong))", label: "" },
  approval: { stroke: "rgb(var(--c-human))", dash: "5 4", label: "approval" },
  error: { stroke: "rgb(var(--s-danger))", dash: "4 4", label: "error" },
  retry: { stroke: "rgb(var(--s-warn))", dash: "2 4", label: "retry" },
  parallel: { stroke: "rgb(var(--c-worker))", dash: "8 3", label: "parallel" },
};

function toNodes(spec: ProjectSpec, selectedId: string | null, execStatus?: Record<string, string>): Node[] {
  const issueIds = new Set((spec.validation.issues ?? []).filter((i) => i.concept_id).map((i) => i.concept_id));
  return flatten(spec).map((c) => ({
    id: c.id,
    type: "concept",
    position: { x: c.layout.x, y: c.layout.y },
    data: { concept: c, hasIssue: issueIds.has(c.id), execStatus: execStatus?.[c.id] },
    selected: c.id === selectedId,
  }));
}

function toEdges(spec: ProjectSpec): Edge[] {
  return spec.connections.map((conn) => {
    const s = EDGE_STYLE[conn.kind] ?? EDGE_STYLE.flow;
    return {
      id: conn.id,
      source: conn.source,
      target: conn.target,
      label: conn.label || undefined,
      animated: conn.kind === "flow",
      style: { stroke: s.stroke, strokeWidth: 1.6, strokeDasharray: s.dash },
      labelStyle: { fill: "rgb(var(--muted))", fontSize: 10, fontWeight: 500 },
      labelBgStyle: { fill: "rgb(var(--surface))", fillOpacity: 0.9 },
      labelBgPadding: [4, 2] as [number, number],
      labelBgBorderRadius: 4,
      markerEnd: { type: MarkerType.ArrowClosed, color: s.stroke, width: 14, height: 14 },
    };
  });
}

interface Props {
  spec: ProjectSpec;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  onChanged: () => void;
  execStatus?: Record<string, string>;
}

function Inner({ spec, selectedId, onSelect, onChanged, execStatus }: Props) {
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>(toNodes(spec, selectedId, execStatus));
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(toEdges(spec));
  const saveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const specKey = useMemo(
    () => `${spec.id}:${spec.connections.length}:${flatten(spec).length}:${spec.meta.updated_at}`,
    [spec],
  );

  // Re-sync when the canonical spec changes (add/remove/auto-layout).
  useEffect(() => {
    setNodes(toNodes(spec, selectedId, execStatus));
    setEdges(toEdges(spec));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [specKey]);

  // Reflect selection without rebuilding.
  useEffect(() => {
    setNodes((ns) => ns.map((n) => ({ ...n, selected: n.id === selectedId })));
  }, [selectedId, setNodes]);

  // Reflect execution status without rebuilding positions.
  useEffect(() => {
    setNodes((ns) =>
      ns.map((n) => ({ ...n, data: { ...n.data, execStatus: execStatus?.[n.id] } })),
    );
  }, [execStatus, setNodes]);

  const persistLayout = useCallback(() => {
    const layout: Record<string, { x: number; y: number; collapsed: boolean }> = {};
    setNodes((ns) => {
      for (const n of ns) layout[n.id] = { x: n.position.x, y: n.position.y, collapsed: true };
      return ns;
    });
    api.saveLayout(spec.id, layout).catch(() => {});
  }, [setNodes, spec.id]);

  const handleNodesChange = useCallback(
    (changes: NodeChange[]) => {
      onNodesChange(changes);
      if (changes.some((c) => c.type === "position" && !c.dragging)) {
        if (saveTimer.current) clearTimeout(saveTimer.current);
        saveTimer.current = setTimeout(persistLayout, 400);
      }
    },
    [onNodesChange, persistLayout],
  );

  const onConnect = useCallback(
    (c: RFConnection) => {
      if (!c.source || !c.target) return;
      api.connect(spec.id, c.source, c.target).then(onChanged).catch(() => {});
    },
    [spec.id, onChanged],
  );

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={nodeTypes}
      onNodesChange={handleNodesChange}
      onEdgesChange={onEdgesChange}
      onConnect={onConnect}
      onNodeClick={(_, n) => onSelect(n.id)}
      onPaneClick={() => onSelect(null)}
      fitView
      fitViewOptions={{ padding: 0.25 }}
      minZoom={0.2}
      maxZoom={1.8}
      proOptions={{ hideAttribution: true }}
      defaultEdgeOptions={{ type: "default" }}
    >
      <Background variant={BackgroundVariant.Dots} gap={22} size={1} color="rgb(var(--grid))" />
      <Controls className="!border-border !bg-surface !shadow-e2 [&_button]:!border-border [&_button]:!bg-surface [&_button]:!fill-muted [&_button:hover]:!bg-surface-2" />
      <MiniMap
        pannable
        zoomable
        className="!bg-surface !border !border-border"
        maskColor="rgb(var(--bg) / 0.6)"
        nodeColor={(n) => {
          const t = (n.data as { concept?: { type?: keyof typeof CONCEPTS } })?.concept?.type;
          return t ? `rgb(var(--c-${CONCEPTS[t].color}))` : "rgb(var(--border-strong))";
        }}
      />
    </ReactFlow>
  );
}

export function FlowCanvas(props: Props) {
  return (
    <ReactFlowProvider>
      <Inner {...props} />
    </ReactFlowProvider>
  );
}
