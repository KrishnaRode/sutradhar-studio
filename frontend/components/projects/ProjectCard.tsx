import Link from "next/link";
import clsx from "clsx";
import { Boxes } from "lucide-react";
import type { ProjectSummary } from "@/lib/types";

const STATUS_STYLE: Record<string, string> = {
  ok: "text-ok",
  warnings: "text-warn",
  errors: "text-danger",
  unknown: "text-faint",
};

export function ProjectCard({ project }: { project: ProjectSummary }) {
  return (
    <Link
      href={`/projects/${project.id}`}
      className="group card flex flex-col p-4 transition hover:border-accent/50 hover:shadow-e2"
    >
      <div className="mb-2 flex items-start justify-between gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-surface-3 text-accent">
          <Boxes size={16} />
        </div>
        <span className={clsx("text-[11px] font-medium capitalize", STATUS_STYLE[project.validation] ?? "text-faint")}>
          {project.validation}
        </span>
      </div>
      <div className="truncate text-sm font-semibold group-hover:text-accent">{project.name}</div>
      <p className="mt-0.5 line-clamp-2 text-xs text-muted">
        {project.tagline || project.description || "No description yet."}
      </p>
      <div className="mt-3 flex items-center gap-2 text-[11px] text-faint">
        <span className="chip !px-2 !py-0.5">{project.concepts} concepts</span>
        <span className="chip !px-2 !py-0.5">{project.framework}</span>
      </div>
    </Link>
  );
}
