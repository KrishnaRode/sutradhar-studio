import { Bug } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function DebugPage() {
  return (
    <ComingSoon
      icon={Bug}
      title="Synchronized debugger"
      description="Step through a run with logs, inputs, outputs, variables, tool calls, model requests and responses — plus run-vs-run comparison."
      slice="Slice 5 — Execution"
    />
  );
}
