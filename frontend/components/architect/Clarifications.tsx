"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { HelpCircle, Check } from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";

const PRIORITY: Record<string, string> = {
  high: "text-danger",
  medium: "text-warn",
  low: "text-faint",
};

export function Clarifications({ projectId }: { projectId: string }) {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["clarifications", projectId],
    queryFn: () => api.clarifications(projectId),
    refetchInterval: 8000,
  });

  const answer = useMutation({
    mutationFn: ({ qid, value }: { qid: string; value: string }) =>
      api.answerClarification(projectId, qid, value),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["clarifications", projectId] }),
  });

  if (!data || data.length === 0) return null;

  return (
    <div className="card p-4">
      <div className="mb-2 flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-faint">
        <HelpCircle size={13} /> Clarifications
      </div>
      <div className="space-y-3">
        {data.map((q) => (
          <div key={q.id}>
            <div className="flex items-start gap-1.5 text-sm">
              <span className={clsx("mt-1 h-1.5 w-1.5 shrink-0 rounded-full", PRIORITY[q.priority] ?? "text-faint", "bg-current")} />
              <span>{q.question}</span>
            </div>
            {q.affects && <div className="ml-3 mt-0.5 text-[11px] text-faint">Affects: {q.affects}</div>}
            <div className="ml-3 mt-2 flex flex-wrap gap-1.5">
              {q.answer ? (
                <span className="chip text-ok">
                  <Check size={12} /> {q.answer}
                </span>
              ) : (
                (q.options.length ? q.options : ["Yes", "No"]).map((opt) => (
                  <button
                    key={opt}
                    disabled={answer.isPending}
                    onClick={() => answer.mutate({ qid: q.id, value: opt })}
                    className="chip hover:border-accent/60 hover:text-fg"
                  >
                    {opt}
                  </button>
                ))
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
