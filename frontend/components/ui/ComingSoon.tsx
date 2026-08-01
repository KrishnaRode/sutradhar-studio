import type { LucideIcon } from "lucide-react";

// A polished placeholder so navigation is never dead — states, not blank screens.
export function ComingSoon({
  icon: Icon,
  title,
  description,
  slice,
}: {
  icon: LucideIcon;
  title: string;
  description: string;
  slice: string;
}) {
  return (
    <div className="flex h-full items-center justify-center p-8">
      <div className="max-w-md text-center animate-fade-up">
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-border bg-surface-2 text-accent">
          <Icon size={28} />
        </div>
        <h2 className="text-lg font-semibold">{title}</h2>
        <p className="mt-1.5 text-sm text-muted">{description}</p>
        <div className="mt-4 inline-flex items-center gap-2 rounded-full border border-border bg-surface-2 px-3 py-1 text-xs text-faint">
          <span className="h-1.5 w-1.5 rounded-full bg-accent" />
          Planned for {slice}
        </div>
      </div>
    </div>
  );
}
