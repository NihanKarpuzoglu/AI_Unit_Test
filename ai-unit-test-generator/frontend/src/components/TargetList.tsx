/*
 * File:    frontend/src/components/TargetList.tsx
 * Project: AI Unit Test Generator
 * Purpose: Right panel, upper part: the target list for unit tests as a
 *          tree (file > class > function, names shown like A::B::C()).
 *          Every item can be expanded, collapsed and removed.
 */
import { useMemo, useState } from "react";
import { ChevronDown, ChevronRight, ChevronsDownUp, ChevronsUpDown, ListChecks, Trash2, X } from "lucide-react";
import type { SymbolNode, Target } from "../types";
import { targetKey } from "../types";
import { KindIcon } from "./ui";

interface Node {
  key: string;
  label: string;
  kind: "file" | "class" | "function";
  remove?: Target[];        // targets removed by the X button; absent = shown as content only
  note?: string;
  line?: number;
  file: string;
  children: Node[];
}

const flat = (symbols: SymbolNode[]): SymbolNode[] => symbols.flatMap((s) => [s, ...flat(s.children)]);
/** Classes and functions with namespaces removed (names stay qualified). */
const content = (symbols: SymbolNode[]): SymbolNode[] =>
  symbols.flatMap((s) => (s.kind === "namespace" ? content(s.children) : [s]));

function buildTree(targets: Target[], cache: Record<string, SymbolNode[]>): Node[] {
  const files: string[] = [];
  targets.forEach((t) => !files.includes(t.file) && files.push(t.file));
  return files.map((file) => {
    const mine = targets.filter((t) => t.file === file);
    const fileT = mine.find((t) => t.kind === "file");
    const classes = mine.filter((t) => t.kind === "class");
    const funcs = mine.filter((t) => t.kind === "function");
    const symbols = cache[file] ?? [];
    const all = flat(symbols);
    const shown = new Set<string>();
    const id = (name: string, line: number) => `${name}@${line}`;

    const contentNode = (s: SymbolNode): Node => ({
      key: `${file}|c|${id(s.qualified_name, s.start_line)}`, label: s.display, kind: s.kind as "class" | "function",
      file, line: s.start_line, children: s.kind === "class" ? content(s.children).map(contentNode) : [],
    });

    const children: Node[] = [];
    for (const c of classes) {
      const inside = funcs.filter((f) => f.name.startsWith(c.name + "::"));
      inside.forEach((f) => shown.add(id(f.name, f.start_line)));
      shown.add(id(c.name, c.start_line));
      const sym = all.find((s) => s.kind === "class" && s.qualified_name === c.name);
      const members = sym ? content(sym.children).filter((m) => !inside.some((f) => f.name === m.qualified_name && f.start_line === m.start_line)) : [];
      members.forEach((m) => shown.add(id(m.qualified_name, m.start_line)));
      children.push({
        key: `${file}|${targetKey(c)}`, label: c.name, kind: "class", remove: [c], file, line: c.start_line,
        children: [
          ...inside.map((f): Node => ({ key: `${file}|${targetKey(f)}`, label: `${f.name}()`, kind: "function", remove: [f], file, line: f.start_line, children: [] })),
          ...members.map(contentNode),
        ],
      });
    }
    for (const f of funcs) {
      if (shown.has(id(f.name, f.start_line))) continue;
      shown.add(id(f.name, f.start_line));
      children.push({ key: `${file}|${targetKey(f)}`, label: `${f.name}()`, kind: "function", remove: [f], file, line: f.start_line, children: [] });
    }
    if (fileT) {
      for (const s of content(symbols)) {
        if (!shown.has(id(s.qualified_name, s.start_line))) children.push(contentNode(s));
      }
    }
    return {
      key: `${file}|file`, label: file, kind: "file", file, children,
      remove: fileT ? [fileT] : mine, note: fileT ? "whole file" : `${mine.length} item${mine.length === 1 ? "" : "s"}`,
    };
  });
}

export default function TargetList(props: {
  targets: Target[]; symbols: Record<string, SymbolNode[]>;
  onRemove: (t: Target[]) => void; onClear: () => void; onOpen: (file: string, line?: number) => void;
}) {
  const tree = useMemo(() => buildTree(props.targets, props.symbols), [props.targets, props.symbols]);
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());
  const [expandedInner, setExpandedInner] = useState<Set<string>>(new Set());

  // Files start expanded, classes start collapsed.
  const isOpen = (n: Node) => (n.kind === "file" ? !collapsed.has(n.key) : expandedInner.has(n.key));
  const toggle = (n: Node) => {
    const [set, update] = n.kind === "file" ? [collapsed, setCollapsed] : [expandedInner, setExpandedInner];
    const next = new Set(set);
    next.has(n.key) ? next.delete(n.key) : next.add(n.key);
    update(next);
  };
  const allKeys = (nodes: Node[], kind: "file" | "inner"): string[] =>
    nodes.flatMap((n) => [...(n.children.length && (kind === "file") === (n.kind === "file") ? [n.key] : []), ...allKeys(n.children, kind)]);

  const render = (n: Node, depth: number) => (
    <div key={n.key}>
      <div className={`row t-row ${n.remove ? "" : "content"}`} style={{ paddingLeft: 6 + depth * 15 }} title={n.kind === "file" ? n.label : `${n.label} - ${n.file}:${n.line}`}>
        <span className="chev" onClick={() => n.children.length && toggle(n)}>
          {n.children.length > 0 ? (isOpen(n) ? <ChevronDown size={14} /> : <ChevronRight size={14} />) : null}
        </span>
        <KindIcon kind={n.kind} />
        <span className={`grow ellipsis link ${n.kind === "file" ? "" : "mono-sm"}`} onClick={() => props.onOpen(n.file, n.line)}>{n.label}</span>
        {n.note && <span className="badge">{n.note}</span>}
        {n.remove && (
          <button className="icon-btn sm danger" title="Remove from the target list" onClick={() => props.onRemove(n.remove!)}><X size={14} /></button>
        )}
      </div>
      {isOpen(n) && n.children.map((c) => render(c, depth + 1))}
    </div>
  );

  return (
    <section className="panel targets">
      <header className="panel-head">
        <ListChecks size={16} />
        <h3>Target list</h3>
        <span className="count">{props.targets.length}</span>
        <span className="grow" />
        <button className="icon-btn sm" title="Expand all" disabled={!tree.length} onClick={() => { setCollapsed(new Set()); setExpandedInner(new Set(allKeys(tree, "inner"))); }}><ChevronsUpDown size={15} /></button>
        <button className="icon-btn sm" title="Collapse all" disabled={!tree.length} onClick={() => { setCollapsed(new Set(allKeys(tree, "file"))); setExpandedInner(new Set()); }}><ChevronsDownUp size={15} /></button>
        <button className="icon-btn sm danger" title="Remove everything" disabled={!tree.length} onClick={props.onClear}><Trash2 size={15} /></button>
      </header>
      <div className="panel-scroll">
        {tree.length === 0 ? (
          <div className="empty">
            The target list is empty.<br />Use the <b>+</b> buttons to add source files, classes or functions you want unit tests for.
          </div>
        ) : tree.map((n) => render(n, 0))}
      </div>
    </section>
  );
}
