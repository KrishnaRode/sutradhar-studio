import { Wrench } from "lucide-react";
import { ComingSoon } from "@/components/ui/ComingSoon";

export default function SkillLibraryPage() {
  return (
    <ComingSoon
      icon={Wrench}
      title="Skill Library"
      description="Built-in, custom Python, and API skills — reusable capabilities with risk tiers and permissions."
      slice="Later"
    />
  );
}
