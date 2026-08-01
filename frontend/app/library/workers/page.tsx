import { Boxes } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function WorkerLibraryPage() {
  return (
    <ComingSoon
      icon={Boxes}
      title="Worker Library"
      description="Save reusable Workers with their brain, skills, knowledge, rules, memory and I/O contracts, and drop them into any project."
      slice="Later"
    />
  );
}
