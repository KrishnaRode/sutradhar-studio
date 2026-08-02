// Thin API client. All requests go through Next's /api rewrite to the FastAPI backend.

import type {
  Clarification,
  OllamaStatus,
  ProjectSpec,
  ProjectSummary,
  TemplateInfo,
} from "./types";

async function j<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

const req = (path: string, init?: RequestInit) =>
  fetch(path, { headers: { "content-type": "application/json" }, ...init });

export const api = {
  // system / providers
  ollamaStatus: () => req("/api/providers/ollama/status").then(j<OllamaStatus>),
  router: () =>
    req("/api/providers/router").then(
      j<{ table: { task: string; model: string | null; reason: string }[]; installed: string[] }>,
    ),
  hardware: () =>
    req("/api/providers/hardware").then(
      j<{ total_ram_gb: number; profile: string; suggested_tier: string; warning: string }>,
    ),

  // settings
  getSettings: () => req("/api/settings").then(j<Record<string, unknown>>),
  updateSettings: (patch: Record<string, unknown>) =>
    req("/api/settings", { method: "PUT", body: JSON.stringify({ patch }) }).then(
      j<Record<string, unknown>>,
    ),

  // projects
  listProjects: () =>
    req("/api/projects").then(j<{ projects: ProjectSummary[] }>).then((d) => d.projects),
  getProject: (id: string) => req(`/api/projects/${id}`).then(j<ProjectSpec>),
  createProject: (body: { name: string; description?: string; requirement?: string; template?: string }) =>
    req("/api/projects", { method: "POST", body: JSON.stringify(body) }).then(j<ProjectSpec>),
  deleteProject: (id: string) => req(`/api/projects/${id}`, { method: "DELETE" }).then(j<void>),
  importProject: (spec: unknown) =>
    req("/api/projects/import", { method: "POST", body: JSON.stringify(spec) }).then(j<ProjectSpec>),

  // concepts / canvas
  addConcept: (id: string, type: string, name: string, payload: Record<string, unknown> = {}) =>
    req(`/api/projects/${id}/concepts`, {
      method: "POST",
      body: JSON.stringify({ type, name, payload }),
    }).then(j<ProjectSpec>),
  updateConcept: (id: string, cid: string, patch: Record<string, unknown>) =>
    req(`/api/projects/${id}/concepts/${cid}`, { method: "PATCH", body: JSON.stringify(patch) }).then(
      j<ProjectSpec>,
    ),
  deleteConcept: (id: string, cid: string) =>
    req(`/api/projects/${id}/concepts/${cid}`, { method: "DELETE" }).then(j<ProjectSpec>),
  connect: (id: string, source: string, target: string, kind = "flow", label?: string) =>
    req(`/api/projects/${id}/connections`, {
      method: "POST",
      body: JSON.stringify({ source, target, kind, label }),
    }).then(j<ProjectSpec>),
  disconnect: (id: string, eid: string) =>
    req(`/api/projects/${id}/connections/${eid}`, { method: "DELETE" }).then(j<ProjectSpec>),
  saveLayout: (id: string, layout: Record<string, { x: number; y: number; collapsed: boolean }>) =>
    req(`/api/projects/${id}/layout`, { method: "PUT", body: JSON.stringify({ layout }) }).then(
      j<{ ok: boolean }>,
    ),
  autoLayout: (id: string) =>
    req(`/api/projects/${id}/auto-layout`, { method: "POST" }).then(j<ProjectSpec>),
  validate: (id: string) => req(`/api/projects/${id}/validate`, { method: "POST" }).then(j<unknown>),

  // architect
  clarifications: (id: string) =>
    req(`/api/projects/${id}/clarifications`)
      .then(j<{ clarifications: Clarification[] }>)
      .then((d) => d.clarifications),
  answerClarification: (id: string, qid: string, answer: string) =>
    req(`/api/projects/${id}/clarifications/${qid}/answer`, {
      method: "POST",
      body: JSON.stringify({ answer }),
    }).then(j<{ ok: boolean }>),
  modify: (id: string, instruction: string) =>
    req(`/api/projects/${id}/architect/modify`, {
      method: "POST",
      body: JSON.stringify({ instruction }),
    }).then(j<{ applied: string[]; spec: ProjectSpec }>),
  architectStatus: (id: string) =>
    req(`/api/projects/${id}/architect/status`).then(j<{ running: boolean }>),

  // run input file upload (multipart — do not set content-type; the browser sets the boundary)
  uploadRunFile: (id: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`/api/projects/${id}/uploads`, { method: "POST", body: form }).then(
      j<{ filename: string; path: string; rows: Record<string, unknown>[]; columns: string[]; count: number; preview: Record<string, unknown>[] }>,
    );
  },

  // templates
  templates: () => req("/api/templates").then(j<{ templates: TemplateInfo[] }>).then((d) => d.templates),
  instantiateTemplate: (key: string) =>
    req(`/api/templates/${key}/instantiate`, { method: "POST" }).then(j<ProjectSpec>),

  // generation + export
  generate: (id: string) =>
    req(`/api/projects/${id}/generate`, { method: "POST" }).then(j<GenerationResult>),
  manifest: (id: string) =>
    req(`/api/projects/${id}/generated`).then(j<{ manifest: { path: string; size: number }[] }>),
  readGeneratedFile: (id: string, path: string) =>
    req(`/api/projects/${id}/generated/file?path=${encodeURIComponent(path)}`).then(
      j<{ path: string; content: string }>,
    ),
  exportZipUrl: (id: string) => `/api/projects/${id}/export/zip`,
  exportSpecUrl: (id: string) => `/api/projects/${id}/spec`,

  // versions
  versions: (id: string) =>
    req(`/api/projects/${id}/versions`).then(j<{ versions: VersionInfo[] }>).then((d) => d.versions),
  snapshot: (id: string, name: string, notes = "") =>
    req(`/api/projects/${id}/versions`, { method: "POST", body: JSON.stringify({ name, notes }) }).then(
      j<{ number: number }>,
    ),
  restoreVersion: (id: string, number: number) =>
    req(`/api/projects/${id}/versions/${number}/restore`, { method: "POST" }).then(j<ProjectSpec>),
  diffVersions: (id: string, a: number, b: number) =>
    req(`/api/projects/${id}/versions/${a}/diff/${b}`).then(j<VersionDiff>),
};

export interface GenerationResult {
  status: string;
  file_count: number;
  static: { status: string; files_checked: number; issues: { file?: string; message: string }[] };
  runtime: { status: string; output: string; issues: { message: string }[] };
  manifest: { path: string; size: number }[];
}

export interface VersionInfo {
  number: number;
  name: string;
  notes: string;
  parent?: number | null;
  created_at: string;
}

export interface VersionDiff {
  from: number;
  to: number;
  added: string[];
  removed: string[];
  concept_count: { from: number; to: number };
  framework: { from: string; to: string; changed: boolean };
  connections: { from: number; to: number };
}

// SSE (EventSource) connects DIRECTLY to the backend, bypassing the Next.js dev proxy.
// The dev proxy buffers streaming responses, which stalls Server-Sent Events in the
// browser (curl works because it uses a fresh connection). CORS on the backend allows
// http://localhost:3000, so cross-origin EventSource works. Regular fetch API calls
// still go through the /api rewrite (buffering is fine for non-streaming requests).
export const SSE_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export const architectStreamUrl = (id: string, restart = false) =>
  `${SSE_BASE}/api/projects/${id}/architect/stream${restart ? "?restart=1" : ""}`;

export const runStreamUrl = (runId: string) => `${SSE_BASE}/api/runs/${runId}/stream`;
