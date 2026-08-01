"use client";

import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Sparkles } from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";

export default function TemplatesPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const { data: templates } = useQuery({ queryKey: ["templates"], queryFn: api.templates });

  const use = useMutation({
    mutationFn: (key: string) => api.instantiateTemplate(key),
    onSuccess: (spec) => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      router.push(`/projects/${spec.id}/canvas`);
    },
  });

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl px-8 py-10">
        <div className="mb-1 flex items-center gap-2 text-sm text-accent">
          <Sparkles size={15} /> Templates
        </div>
        <h1 className="text-xl font-semibold tracking-tight">Start from a proven design</h1>
        <p className="text-sm text-muted">Editable, local, and fully yours once instantiated.</p>

        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {templates?.map((t) => (
            <div key={t.key} className={clsx("card flex flex-col p-5", t.featured && "border-accent/40")}>
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">{t.name}</h3>
                {t.featured && <span className="chip !py-0.5 text-[10px] text-accent">Featured</span>}
              </div>
              <p className="mt-1.5 flex-1 text-xs text-muted">{t.summary}</p>
              <div className="mt-3 flex flex-wrap gap-1">
                {t.highlights.map((h) => (
                  <span key={h} className="chip !px-2 !py-0.5 text-[10px]">{h}</span>
                ))}
              </div>
              <div className="mt-4 flex items-center justify-between">
                <span className="text-[11px] text-faint">{t.concepts} concepts</span>
                <button
                  className="btn-primary text-xs disabled:opacity-50"
                  onClick={() => use.mutate(t.key)}
                  disabled={use.isPending}
                >
                  {use.isPending && use.variables === t.key ? <Loader2 size={13} className="animate-spin" /> : null}
                  Use template
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
