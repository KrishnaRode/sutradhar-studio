"use client";

import { useMemo } from "react";

// Lightweight, dependency-free syntax highlighter (Python / TS / JSON / Markdown).
// Tokenizes raw source and escapes every token, so it is XSS-safe.
const KEYWORDS =
  "from|import|def|class|return|if|elif|else|for|while|try|except|finally|with|as|async|await|" +
  "True|False|None|and|or|not|in|is|lambda|raise|yield|pass|break|continue|global|" +
  "const|let|var|function|export|type|interface|new|extends|implements|public|private";

const TOKEN_RE = new RegExp(
  `(#.*$|//.*$)` + // comments
    `|("""[\\s\\S]*?"""|'''[\\s\\S]*?'''|"(?:[^"\\\\]|\\\\.)*"|'(?:[^'\\\\]|\\\\.)*'|\`(?:[^\`\\\\]|\\\\.)*\`)` + // strings
    `|\\b(\\d+\\.?\\d*)\\b` + // numbers
    `|\\b(${KEYWORDS})\\b`, // keywords
  "gm",
);

const COLORS = {
  comment: "rgb(var(--faint))",
  string: "rgb(var(--s-ok))",
  number: "rgb(var(--s-warn))",
  keyword: "rgb(var(--accent-2))",
};

function escapeHtml(s: string) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function highlight(code: string): string {
  let out = "";
  let last = 0;
  let m: RegExpExecArray | null;
  TOKEN_RE.lastIndex = 0;
  while ((m = TOKEN_RE.exec(code)) !== null) {
    out += escapeHtml(code.slice(last, m.index));
    const [full, comment, str, num] = m;
    const color = comment ? COLORS.comment : str ? COLORS.string : num ? COLORS.number : COLORS.keyword;
    out += `<span style="color:${color}">${escapeHtml(full)}</span>`;
    last = m.index + full.length;
    if (full.length === 0) TOKEN_RE.lastIndex++; // guard against zero-width
  }
  out += escapeHtml(code.slice(last));
  return out;
}

export function CodeViewer({ content }: { content: string }) {
  const lines = useMemo(() => content.split("\n"), [content]);
  const html = useMemo(() => highlight(content), [content]);

  return (
    <div className="relative h-full overflow-auto bg-bg font-mono text-[12.5px] leading-[1.6]">
      <div className="flex min-w-full">
        <div className="sticky left-0 select-none border-r border-border bg-surface px-3 py-3 text-right text-faint">
          {lines.map((_, i) => (
            <div key={i}>{i + 1}</div>
          ))}
        </div>
        <pre className="flex-1 overflow-visible px-4 py-3 text-fg">
          <code dangerouslySetInnerHTML={{ __html: html }} />
        </pre>
      </div>
    </div>
  );
}
