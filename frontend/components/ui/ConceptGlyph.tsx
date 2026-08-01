import clsx from "clsx";
import { CONCEPTS } from "@/lib/concepts";
import type { ConceptType } from "@/lib/types";

// Renders a concept's icon inside its shape + color — used in cards, legends, canvas.
export function ConceptGlyph({ type, size = 34 }: { type: ConceptType; size?: number }) {
  const meta = CONCEPTS[type];
  const Icon = meta.icon;
  const shapeClass: Record<string, string> = {
    rounded: "rounded-lg",
    pill: "rounded-full",
    circle: "rounded-full",
    hex: "rounded-lg rotate-0", // approximated with rounded; border adds distinction
    diamond: "rounded-md rotate-45",
    cut: "rounded-lg [clip-path:polygon(0_0,100%_0,100%_78%,78%_100%,0_100%)]",
    trapezoid: "rounded-md [clip-path:polygon(12%_0,88%_0,100%_100%,0_100%)]",
    tag: "rounded-md [clip-path:polygon(0_0,82%_0,100%_50%,82%_100%,0_100%)]",
  };
  const iconWrap = meta.shape === "diamond" ? "-rotate-45" : "";
  return (
    <div
      className={clsx("flex items-center justify-center border", shapeClass[meta.shape])}
      style={{
        width: size,
        height: size,
        background: `rgb(var(--c-${meta.color}) / 0.14)`,
        borderColor: `rgb(var(--c-${meta.color}) / 0.5)`,
        color: `rgb(var(--c-${meta.color}))`,
      }}
    >
      <span className={iconWrap}>
        <Icon size={size * 0.45} />
      </span>
    </div>
  );
}
