// Concept semantics: each of the eight first-class concepts gets a distinct icon,
// color token, shape and connector style — never distinguished by color alone.

import {
  Boxes,
  Bot,
  Cpu,
  Database,
  FileOutput,
  GitBranch,
  type LucideIcon,
  UserCheck,
  Wrench,
  Zap,
} from "lucide-react";
import type { ConceptType } from "./types";

export interface ConceptMeta {
  label: string;
  plural: string;
  icon: LucideIcon;
  color: string; // tailwind color token name
  shape: "rounded" | "pill" | "hex" | "diamond" | "cut" | "circle" | "trapezoid" | "tag";
  blurb: string;
}

export const CONCEPTS: Record<ConceptType, ConceptMeta> = {
  trigger: {
    label: "Trigger",
    plural: "Triggers",
    icon: Zap,
    color: "trigger",
    shape: "circle",
    blurb: "Starts a workflow",
  },
  manager: {
    label: "Manager",
    plural: "Managers",
    icon: Boxes,
    color: "manager",
    shape: "hex",
    blurb: "Coordinates workers & routing",
  },
  worker: {
    label: "Worker",
    plural: "Workers",
    icon: Bot,
    color: "worker",
    shape: "rounded",
    blurb: "Owns one responsibility",
  },
  skill: {
    label: "Skill",
    plural: "Skills",
    icon: Wrench,
    color: "skill",
    shape: "pill",
    blurb: "A callable capability",
  },
  knowledge: {
    label: "Knowledge",
    plural: "Knowledge",
    icon: Database,
    color: "knowledge",
    shape: "cut",
    blurb: "Information workers can read",
  },
  rule: {
    label: "Rule",
    plural: "Rules",
    icon: GitBranch,
    color: "rule",
    shape: "diamond",
    blurb: "Deterministic decision",
  },
  human: {
    label: "Human",
    plural: "Humans",
    icon: UserCheck,
    color: "human",
    shape: "tag",
    blurb: "Review / approval step",
  },
  output: {
    label: "Output",
    plural: "Outputs",
    icon: FileOutput,
    color: "output",
    shape: "trapezoid",
    blurb: "Final or intermediate result",
  },
};

export const WORKER_TYPE_META: Record<string, { label: string; icon: LucideIcon; hint: string }> = {
  ai: { label: "AI", icon: Bot, hint: "Uses a language model to reason" },
  deterministic: { label: "Code", icon: Cpu, hint: "Procedural code, no LLM" },
  hybrid: { label: "Hybrid", icon: Boxes, hint: "AI reasoning + deterministic code" },
};

export const CONCEPT_ORDER: ConceptType[] = [
  "trigger",
  "manager",
  "worker",
  "skill",
  "knowledge",
  "rule",
  "human",
  "output",
];

// Map a concept's group name (as it appears in spec.concepts) to the singular type.
export const GROUP_TO_TYPE: Record<string, ConceptType> = {
  managers: "manager",
  workers: "worker",
  skills: "skill",
  knowledge: "knowledge",
  rules: "rule",
  humans: "human",
  triggers: "trigger",
  outputs: "output",
};
