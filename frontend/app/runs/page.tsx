import { Play } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function RunsPage() {
  return (
    <ComingSoon
      icon={Play}
      title="Runs"
      description="Every local workflow execution, with status, timeline events, token usage and artifacts."
      slice="Slice 5 — Execution"
    />
  );
}
