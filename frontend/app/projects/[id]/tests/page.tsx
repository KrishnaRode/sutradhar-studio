import { FlaskConical } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function TestsPage() {
  return (
    <ComingSoon
      icon={FlaskConical}
      title="Test scenarios & simulation"
      description="Define scenarios with expected branches and approvals, mock skills and knowledge, and auto-generate unit, workflow and rule tests."
      slice="Slice 5/6"
    />
  );
}
