"use client";

import { useEffect, useState } from "react";
import { Timer } from "lucide-react";

function fmt(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${m}:${r.toString().padStart(2, "0")}`;
}

export function ElapsedTimer({
  startedAt,
  endedAt,
  running,
}: {
  startedAt?: number;
  endedAt?: number;
  running: boolean;
}) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(t);
  }, [running]);

  if (!startedAt) return null;
  const elapsed = (endedAt ?? (running ? now : startedAt)) - startedAt;

  return (
    <span className="chip font-mono tabular-nums" title="Elapsed time">
      <Timer size={12} className={running ? "text-accent" : "text-faint"} />
      {fmt(elapsed)}
    </span>
  );
}
