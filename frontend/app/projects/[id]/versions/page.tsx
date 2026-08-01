import { GitCompare } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function VersionsPage() {
  return (
    <ComingSoon
      icon={GitCompare}
      title="Version history & diff"
      description="Each architecture change can become a named version. Compare, restore, and inspect architecture and generated-file diffs."
      slice="Slice 7 — Export & Versions"
    />
  );
}
