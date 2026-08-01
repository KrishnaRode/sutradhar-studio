"use client";

import { useMemo, useState } from "react";
import { ChevronRight, File, FileCode, FileJson, FileText, Folder, FolderOpen } from "lucide-react";
import clsx from "clsx";

interface TreeNode {
  name: string;
  path: string;
  children: Record<string, TreeNode>;
  isFile: boolean;
}

function buildTree(paths: string[]): TreeNode {
  const root: TreeNode = { name: "", path: "", children: {}, isFile: false };
  for (const p of paths) {
    const parts = p.split("/");
    let node = root;
    parts.forEach((part, i) => {
      const isFile = i === parts.length - 1;
      if (!node.children[part]) {
        node.children[part] = {
          name: part,
          path: parts.slice(0, i + 1).join("/"),
          children: {},
          isFile,
        };
      }
      node = node.children[part];
    });
  }
  return root;
}

function fileIcon(name: string) {
  if (name.endsWith(".py") || name.endsWith(".ts") || name.endsWith(".tsx")) return FileCode;
  if (name.endsWith(".json")) return FileJson;
  if (name.endsWith(".md")) return FileText;
  return File;
}

function Node({
  node,
  depth,
  selected,
  onSelect,
}: {
  node: TreeNode;
  depth: number;
  selected: string | null;
  onSelect: (path: string) => void;
}) {
  const [open, setOpen] = useState(depth < 2);
  const children = Object.values(node.children).sort((a, b) => {
    if (a.isFile !== b.isFile) return a.isFile ? 1 : -1;
    return a.name.localeCompare(b.name);
  });

  if (node.isFile) {
    const Icon = fileIcon(node.name);
    return (
      <button
        onClick={() => onSelect(node.path)}
        className={clsx(
          "flex w-full items-center gap-1.5 rounded px-1.5 py-1 text-left text-[13px] transition",
          selected === node.path ? "bg-accent/15 text-accent" : "text-muted hover:bg-surface-2 hover:text-fg",
        )}
        style={{ paddingLeft: depth * 12 + 8 }}
      >
        <Icon size={14} className="shrink-0 opacity-70" />
        <span className="truncate">{node.name}</span>
      </button>
    );
  }

  return (
    <div>
      {node.name && (
        <button
          onClick={() => setOpen((o) => !o)}
          className="flex w-full items-center gap-1 rounded px-1.5 py-1 text-left text-[13px] font-medium text-fg hover:bg-surface-2"
          style={{ paddingLeft: depth * 12 + 4 }}
        >
          <ChevronRight size={13} className={clsx("shrink-0 transition", open && "rotate-90")} />
          {open ? <FolderOpen size={14} className="shrink-0 text-accent" /> : <Folder size={14} className="shrink-0 text-muted" />}
          <span className="truncate">{node.name}</span>
        </button>
      )}
      {open &&
        children.map((c) => (
          <Node key={c.path} node={c} depth={node.name ? depth + 1 : depth} selected={selected} onSelect={onSelect} />
        ))}
    </div>
  );
}

export function FileTree({
  paths,
  selected,
  onSelect,
}: {
  paths: string[];
  selected: string | null;
  onSelect: (path: string) => void;
}) {
  const tree = useMemo(() => buildTree(paths), [paths]);
  return <div className="py-1">{Object.values(tree.children).length > 0 && <Node node={tree} depth={0} selected={selected} onSelect={onSelect} />}</div>;
}
