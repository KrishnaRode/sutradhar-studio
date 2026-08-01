"use client";

import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, ChevronUp, Info, XCircle } from "lucide-react";
import clsx from "clsx";
import type { ProjectSpec } from "@/lib/types";

const SEV = {
  error: { icon: XCircle, color: "text-danger" },
  warning: { icon: AlertTriangle, color: "text-warn" },
  info: { icon: Info, color: "text-knowledge" },
};

export function ValidationDock({ spec, onSelect }: { spec: ProjectSpec; onSelect: (id: string) => void }) {
  const [open, setOpen] = useState(false);
  const issues = spec.validation.issues ?? [];
  const status = spec.validation.status;

  const counts = {
    error: issues.filter((i) => i.severity === "error").length,
    warning: issues.filter((i) => i.severity === "warning").length,
    info: issues.filter((i) => i.severity === "info").length,
  };

  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-10 flex flex-col items-center p-3">
      <div className="pointer-events-auto w-full max-w-2xl overflow-hidden rounded-xl border border-border bg-surface/95 shadow-e3 backdrop-blur">
        <button onClick={() => setOpen((o) => !o)} className="flex w-full items-center gap-3 px-4 py-2.5 text-sm">
          {status === "ok" ? (
            <CheckCircle2 size={16} className="text-ok" />
          ) : status === "errors" ? (
            <XCircle size={16} className="text-danger" />
          ) : (
            <AlertTriangle size={16} className="text-warn" />
          )}
          <span className="font-medium capitalize">
            {status === "ok" ? "Architecture valid" : `Validation: ${status}`}
          </span>
          <span className="flex items-center gap-2 text-xs text-faint">
            {counts.error > 0 && <span className="text-danger">{counts.error} errors</span>}
            {counts.warning > 0 && <span className="text-warn">{counts.warning} warnings</span>}
            {counts.info > 0 && <span>{counts.info} hints</span>}
          </span>
          <ChevronUp size={15} className={clsx("ml-auto text-faint transition", open && "rotate-180")} />
        </button>
        <AnimatePresence>
          {open && issues.length > 0 && (
            <motion.div
              initial={{ height: 0 }}
              animate={{ height: "auto" }}
              exit={{ height: 0 }}
              className="max-h-64 overflow-y-auto border-t border-border"
            >
              {issues.map((issue, i) => {
                const s = SEV[issue.severity];
                const Icon = s.icon;
                return (
                  <button
                    key={i}
                    onClick={() => issue.concept_id && onSelect(issue.concept_id)}
                    className="flex w-full items-start gap-2.5 px-4 py-2.5 text-left text-sm hover:bg-surface-2"
                  >
                    <Icon size={15} className={clsx("mt-0.5 shrink-0", s.color)} />
                    <div>
                      <div>{issue.message}</div>
                      {issue.suggestion && <div className="text-xs text-faint">{issue.suggestion}</div>}
                    </div>
                  </button>
                );
              })}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
