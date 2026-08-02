// Mirrors the backend canonical spec (backend/app/models/spec.py). Kept loose where the
// backend is authoritative; the canvas only needs a subset strongly typed.

export type ConceptType =
  | "manager"
  | "worker"
  | "skill"
  | "knowledge"
  | "rule"
  | "human"
  | "trigger"
  | "output";

export type WorkerType = "ai" | "deterministic" | "hybrid";
export type RiskTier = "low" | "medium" | "high";
export type ConnectionKind = "flow" | "retry" | "error" | "approval" | "parallel";

export interface Brain {
  provider: string;
  model?: string | null;
  temperature: number;
  context_size: number;
  reasoning_mode: string;
  system_instruction?: string | null;
  max_iterations: number;
  timeout: number;
  fallback_model?: string | null;
}

export interface ConceptBase {
  id: string;
  type: ConceptType;
  name: string;
  display_name: string;
  description: string;
  tags: string[];
  icon?: string | null;
  // type-specific fields (loosely typed)
  worker_type?: WorkerType;
  responsibility?: string;
  goal?: string;
  category?: string;
  brain?: Brain | null;
  skills?: string[];
  knowledge?: string[];
  memory?: string;
  rules?: string[];
  mode?: string;
  strategy?: string;
  capability?: string;
  risk?: RiskTier;
  requires_approval?: boolean;
  impl?: string;
  source?: string;
  expression?: string;
  branch_true?: string | null;
  branch_false?: string | null;
  actions?: string[];
  resume_target?: string | null;
  kind?: string;
  format?: string;
}

export interface Connection {
  id: string;
  source: string;
  target: string;
  kind: ConnectionKind;
  label?: string | null;
}

export interface LayoutEntry {
  x: number;
  y: number;
  collapsed: boolean;
}

export interface ValidationIssue {
  severity: "error" | "warning" | "info";
  code: string;
  message: string;
  concept_id?: string | null;
  suggestion?: string | null;
}

export interface Decision {
  topic: string;
  decision: string;
  reason: string;
}

export interface ProjectSpec {
  schema_version: string;
  id: string;
  meta: {
    name: string;
    slug: string;
    description: string;
    tagline: string;
    created_at: string;
    updated_at: string;
  };
  requirement: {
    raw: string;
    goal: string;
    users: string[];
    inputs: string[];
    outputs: string[];
    business_rules: string[];
    data_sources: string[];
    integrations: string[];
    human_approvals: string[];
    persistence: string[];
    deployment: string;
    uncertainties: string[];
    constraints: Record<string, unknown>;
  };
  concepts: Record<string, ConceptBase[]> & {
    managers: ConceptBase[];
    workers: ConceptBase[];
    skills: ConceptBase[];
    knowledge: ConceptBase[];
    rules: ConceptBase[];
    humans: ConceptBase[];
    triggers: ConceptBase[];
    outputs: ConceptBase[];
  };
  connections: Connection[];
  layout: Record<string, LayoutEntry>;
  technology: {
    framework: string;
    framework_reason: string;
    stack: string[];
    output_profile: string;
  };
  decisions: Decision[];
  validation: { status: string; issues: ValidationIssue[]; ran_at?: string | null };
  version: { number: number; name: string; notes: string; parent?: number | null };
  fit?: { fit: string; reason: string; recommendation: string } | null;
}

export interface ProjectSummary {
  id: string;
  name: string;
  slug: string;
  description: string;
  tagline: string;
  concepts: number;
  framework: string;
  output_profile: string;
  validation: string;
  updated_at: string;
}

export interface Clarification {
  id: string;
  question: string;
  options: string[];
  priority: string;
  affects: string;
  answer?: string | null;
}

export interface OllamaStatus {
  running: boolean;
  base_url: string;
  version?: string | null;
  error?: string | null;
  has_models: boolean;
  models: {
    name: string;
    size: number;
    family: string;
    parameter_size: string;
    fits: boolean;
    warning: string;
  }[];
}

export interface TemplateInfo {
  key: string;
  name: string;
  summary: string;
  concepts: number;
  highlights: string[];
  featured?: boolean;
}

// A flattened concept with its group name, for canvas rendering.
export interface FlatConcept extends ConceptBase {
  layout: LayoutEntry;
}
