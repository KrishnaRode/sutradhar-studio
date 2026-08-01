import { MonitorPlay } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function PresentPage() {
  return (
    <ComingSoon
      icon={MonitorPlay}
      title="Presentation mode"
      description="A clean, animated view of the architecture and execution replay — suitable for reviews, demos and walkthroughs."
      slice="Slice 8 — Polish"
    />
  );
}
