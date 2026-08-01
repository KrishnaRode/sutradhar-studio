import { FlaskConical } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function TestsIndexPage() {
  return (
    <ComingSoon
      icon={FlaskConical}
      title="Tests"
      description="Scenario definitions and generated test suites across all your projects."
      slice="Slice 5/6"
    />
  );
}
