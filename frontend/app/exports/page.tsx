import { Download } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function ExportsPage() {
  return (
    <ComingSoon
      icon={Download}
      title="Exports"
      description="Export a complete standalone repository as a ZIP, or the portable project.sutradhar.json — and re-import it anywhere."
      slice="Slice 7 — Export & Versions"
    />
  );
}
