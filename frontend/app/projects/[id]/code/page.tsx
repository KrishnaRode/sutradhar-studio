import { Code2 } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function CodePage() {
  return (
    <ComingSoon
      icon={Code2}
      title="Generated project explorer"
      description="A staged compiler turns this architecture into a complete, standalone repository — inspect the file tree and source in a Monaco editor, run validation and repair."
      slice="Slice 6 — Generation"
    />
  );
}
