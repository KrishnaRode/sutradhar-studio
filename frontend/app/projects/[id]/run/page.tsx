import { Play } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function RunPage() {
  return (
    <ComingSoon
      icon={Play}
      title="Execution & live visualization"
      description="Run the workflow locally and watch the canvas animate — active workers, human pauses, retries, timeline and per-step model calls."
      slice="Slice 5 — Execution"
    />
  );
}
