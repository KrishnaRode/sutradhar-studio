"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Boxes, Loader2, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import type { ProjectSummary } from "@/lib/types";

const STATUS_STYLE: Record<string, string> = {
  ok: "text-ok",
  warnings: "text-warn",
  errors: "text-danger",
  unknown: "text-faint",
};

export function ProjectCard({ project }: { project: ProjectSummary }) {
  const qc = useQueryClient();
  const [confirming, setConfirming] = useState(false);

  const del = useMutation({
    mutationFn: () => api.deleteProject(project.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });

  const onDeleteClick = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (confirming) del.mutate();
    else {
      setConfirming(true);
      setTimeout(() => setConfirming(false), 3000);
    }
  };

  return (
    <Link
      href={`/projects/${project.id}`}
      className="group card relative flex flex-col p-4 transition hover:border-accent/50 hover:shadow-e2"
    >
      {/* Delete affordance — appears on hover; first click arms, second confirms.
          Opaque background so the "Delete?" label cleanly covers the card instead of showing through. */}
      <button
        onClick={onDeleteClick}
        title={confirming ? "Click again to delete" : "Delete project"}
        className={clsx(
          "absolute right-2 top-2 z-20 flex h-7 items-center gap-1.5 rounded-md px-2 text-xs font-medium transition",
          confirming
            ? "bg-surface-3 text-danger opacity-100 shadow-e2 ring-1 ring-danger/40"
            : "bg-surface/80 text-faint opacity-0 backdrop-blur hover:text-danger group-hover:opacity-100",
        )}
      >
        {del.isPending ? <Loader2 size={13} className="animate-spin" /> : <Trash2 size={13} />}
        {confirming && <span>Delete?</span>}
      </button>

      <div className="mb-2 flex items-start justify-between gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-surface-3 text-accent">
          <Boxes size={16} />
        </div>
        <span className={clsx("mr-9 text-[11px] font-medium capitalize", STATUS_STYLE[project.validation] ?? "text-faint")}>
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
