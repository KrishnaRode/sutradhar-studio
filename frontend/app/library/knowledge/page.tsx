import { Database } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function KnowledgeLibraryPage() {
  return (
    <ComingSoon
      icon={Database}
      title="Knowledge Library"
      description="Uploaded documents, vector collections and data sources — indexed locally with Chroma for retrieval."
      slice="Later"
    />
  );
}
