"use client";

import clsx from "clsx";
import type { OllamaStatus } from "@/lib/types";

export function OllamaBadge({ status }: { status?: OllamaStatus }) {
  const running = status?.running && status?.has_models;
  const label = !status
    ? "Checking…"
    : !status.running
      ? "Ollama offline"
      : !status.has_models
        ? "No models"
        : `${status.models.length} model${status.models.length === 1 ? "" : "s"}`;

  return (
    <div
      className="chip"
      title={
        status?.error ??
        (running ? `Ollama ${status?.version ?? ""} · ${status?.models.map((m) => m.name).join(", ")}` : "Start Ollama with `ollama serve`")
      }
    >
      <span
        className={clsx(
          "h-1.5 w-1.5 rounded-full",
          running ? "bg-ok" : status?.running ? "bg-warn" : "bg-danger animate-pulse-soft",
        )}
      />
      {label}
    </div>
  );
}
