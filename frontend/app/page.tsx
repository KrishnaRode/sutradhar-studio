"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Cpu,
  FolderKanban,
  PencilLine,
  Sparkles,
  ShieldCheck,
} from "lucide-react";
import { api } from "@/lib/api";
import { CONCEPT_ORDER, CONCEPTS } from "@/lib/concepts";
import { ConceptGlyph } from "@/components/ui/ConceptGlyph";
import { ProjectCard } from "@/components/projects/ProjectCard";

export default function HomePage() {
  const router = useRouter();
  const { data: projects } = useQuery({ queryKey: ["projects"], queryFn: api.listProjects });
  const { data: status } = useQuery({ queryKey: ["ollama-status"], queryFn: api.ollamaStatus });
  const { data: hw } = useQuery({ queryKey: ["hardware"], queryFn: api.hardware });

  const recent = projects?.slice(0, 4) ?? [];

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl px-8 py-10">
        {/* Entry modes */}
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <div className="mb-1 flex items-center gap-2 text-sm text-accent">
            <Sparkles size={15} /> Workspace
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">Turn your idea into an agentic application</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-muted">
            Describe what you want to build. Sutradhar designs the architecture, lets you refine it
            visually, runs it locally, and generates the complete project — no API key, no lock-in.
          </p>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <button
              onClick={() => router.push("/projects/new?mode=describe")}
              className="group card relative overflow-hidden p-6 text-left transition hover:border-accent/60 hover:shadow-glow"
            >
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-accent/15 text-accent">
                <PencilLine size={20} />
              </div>
              <div className="text-base font-semibold">Describe your idea</div>
              <p className="mt-1 text-sm text-muted">
                Natural language in, an editable visual architecture out. The architect explains every decision.
              </p>
              <div className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-accent">
                Start describing <ArrowRight size={15} className="transition group-hover:translate-x-1" />
              </div>
            </button>

            <button
              onClick={() => router.push("/projects/new?mode=visual")}
              className="group card relative overflow-hidden p-6 text-left transition hover:border-accent/60 hover:shadow-glow"
            >
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-accent-2/15 text-manager">
                <FolderKanban size={20} />
              </div>
              <div className="text-base font-semibold">Start visually</div>
              <p className="mt-1 text-sm text-muted">
                Begin on a clean canvas and place concepts yourself — with suggestions, validation and auto-layout.
              </p>
              <div className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-manager">
                Open the canvas <ArrowRight size={15} className="transition group-hover:translate-x-1" />
              </div>
            </button>
          </div>
        </motion.div>

        {/* Recent projects */}
        <section className="mt-10">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-muted">Recent projects</h2>
            <Link href="/projects" className="text-xs text-accent hover:underline">
              View all
            </Link>
          </div>
          {recent.length === 0 ? (
            <div className="card flex items-center justify-between p-5 text-sm text-muted">
              <span>No projects yet. Start by describing an idea or open a template.</span>
              <Link href="/templates" className="btn-outline text-xs">
                Browse templates
              </Link>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {recent.map((p) => (
                <ProjectCard key={p.id} project={p} />
              ))}
            </div>
          )}
        </section>

        {/* Status + concept legend */}
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <div className="card p-5">
            <div className="mb-3 flex items-center gap-2 text-sm font-medium">
              <Cpu size={15} className="text-accent" /> Local runtime
            </div>
            <dl className="space-y-2 text-sm">
              <Row label="Ollama" value={status?.running ? `online · ${status.version ?? ""}` : "offline"} ok={status?.running} />
              <Row label="Models" value={status?.has_models ? `${status.models.length} installed` : "none"} ok={status?.has_models} />
              <Row label="Memory" value={hw ? `${hw.total_ram_gb} GB · ${hw.profile}` : "—"} />
            </dl>
            {!status?.running && (
              <p className="mt-3 rounded-md border border-warn/30 bg-warn/10 px-3 py-2 text-xs text-warn">
                Start Ollama with <code className="font-mono">ollama serve</code> to enable the architect.
              </p>
            )}
          </div>

          <div className="card p-5 lg:col-span-2">
            <div className="mb-3 flex items-center gap-2 text-sm font-medium">
              <ShieldCheck size={15} className="text-accent" /> The building blocks
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {CONCEPT_ORDER.map((t) => (
                <div key={t} className="flex items-center gap-2.5">
                  <ConceptGlyph type={t} size={30} />
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold">{CONCEPTS[t].label}</div>
                    <div className="truncate text-[11px] text-faint">{CONCEPTS[t].blurb}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

function Row({ label, value, ok }: { label: string; value: string; ok?: boolean }) {
  return (
    <div className="flex items-center justify-between">
      <dt className="text-muted">{label}</dt>
      <dd className="flex items-center gap-1.5 font-medium">
        {ok !== undefined && (
          <span className={`h-1.5 w-1.5 rounded-full ${ok ? "bg-ok" : "bg-danger"}`} />
        )}
        {value}
      </dd>
    </div>
  );
}
