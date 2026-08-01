"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { FolderKanban, Plus } from "lucide-react";
import { api } from "@/lib/api";
import { EmptyState } from "@/components/ui/EmptyState";
import { ProjectCard } from "@/components/projects/ProjectCard";

export default function ProjectsPage() {
  const { data: projects, isLoading } = useQuery({ queryKey: ["projects"], queryFn: api.listProjects });

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl px-8 py-10">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Projects</h1>
            <p className="text-sm text-muted">Every project is a portable, versioned Sutradhar spec.</p>
          </div>
          <Link href="/projects/new" className="btn-primary text-sm">
            <Plus size={16} /> New project
          </Link>
        </div>

        {isLoading ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="card h-32 animate-pulse-soft bg-surface-2" />
            ))}
          </div>
        ) : projects && projects.length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => (
              <ProjectCard key={p.id} project={p} />
            ))}
          </div>
        ) : (
          <EmptyState
            icon={FolderKanban}
            title="No projects yet"
            description="Describe an idea and let the architect design it, or start from a template."
            action={
              <Link href="/projects/new" className="btn-primary text-sm">
                <Plus size={16} /> Create your first project
              </Link>
            }
          />
        )}
      </div>
    </div>
  );
}
