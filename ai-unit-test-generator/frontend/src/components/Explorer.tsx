/*
 * File:    frontend/src/components/Explorer.tsx
 * Project: AI Unit Test Generator
 * Purpose: Left panel. Shows all project files (source code based option)
 *          or the files that differ between the commits (difference based
 *          option), a search bar for source files, classes and functions,
 *          "+" buttons that add items to the target list, and a checkbox
 *          that adds (or removes) all source files of the list at once.
 *          Test files the engine detected are tagged "test" and left out of
 *          that checkbox (they can still be added one by one).
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, ChevronRight, File, Folder, FolderOpen, Plus, Check, Search, X } from "lucide-react";
import { api, type SearchResult } from "../api";
import type { DiffResult, SymbolNode, Target, TreeNode } from "../types";
import { fileTarget, symbolToTarget, targetKey } from "../types";
import { KindIcon } from "./ui";

interface Props {
  root: string;
  mode: "source" | "diff";
  tree: TreeNode | null;
  diff: DiffResult | null;
  baseCommit: string;
  selected: string;
  onSelect: (path: string, line?: number) => void;
  targetKeys: Set<string>;
  onAdd: (t: Target[]) => void;
  onRemove: (t: Target[]) => void;
  loading: boolean;
}

function AddButton({ target, keys, onAdd, onRemove }: { target: Target; keys: Set<string>; onAdd: Props["onAdd"]; onRemove: Props["onRemove"] }) {
  const added = keys.has(targetKey(target));
  return (
    <button
      className={`add-btn ${added ? "added" : ""}`}
      title={added ? "In the target list - click to remove" : "Add to the target list"}
      onClick={(e) => { e.stopPropagation(); added ? onRemove([target]) : onAdd([target]); }}
    >
      {added ? <Check size={13} /> : <Plus size={13} />}
    </button>
  );
}

/** Checkbox that puts all given source files into the target list, or takes
 *  them out again. Ticked when all are in the list, half-ticked when some are.
 *  ``tests`` = how many test files were left out of ``files``. */
function SelectAll({ files, tests, label, title, p }: { files: string[]; tests: number; label: string; title: string; p: Props }) {
  const box = useRef<HTMLInputElement>(null);
  const added = files.filter((f) => p.targetKeys.has(targetKey(fileTarget(f)))).length;
  const all = files.length > 0 && added === files.length;
  useEffect(() => { if (box.current) box.current.indeterminate = added > 0 && !all; }, [added, all]);
  const left = tests === 1 ? "1 test file is left out" : `${tests} test files are left out`;
  return (
    <label className="check select-all" title={tests ? `${title} ${left}.` : title}>
      <input ref={box} type="checkbox" checked={all} disabled={files.length === 0}
        onChange={(e) => { const ts = files.map(fileTarget); e.target.checked ? p.onAdd(ts) : p.onRemove(ts); }} />
      <span className="grow">
        {label}
        {tests > 0 && <span className="muted small block">{tests === 1 ? "1 test file left out" : `${tests} test files left out`}</span>}
      </span>
      <span className="count">{added > 0 && !all ? `${added} / ${files.length}` : files.length}</span>
    </label>
  );
}

/** Source files (.cpp .hpp .c .h) of the project tree, split into the
 *  project's own test files and the rest. */
function sourceFiles(node: TreeNode | null, out = { code: [] as string[], tests: [] as string[] }) {
  if (!node) return out;
  if (node.type === "file") { if (node.source) (node.test ? out.tests : out.code).push(node.path); }
  else node.children?.forEach((c) => sourceFiles(c, out));
  return out;
}

/** Small tag on test files: why "Select all" leaves them out. */
const TestTag = () => <span className="badge test-tag" title="Test file - left out of the select-all checkbox">test</span>;

function FileTree({ node, depth, open, toggle, p }: { node: TreeNode; depth: number; open: Set<string>; toggle: (path: string) => void; p: Props }) {
  if (node.type === "dir") {
    const isOpen = depth === 0 || open.has(node.path);
    return (
      <>
        {depth > 0 && (
          <div className="row" style={{ paddingLeft: 6 + (depth - 1) * 14 }} onClick={() => toggle(node.path)}>
            {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            {isOpen ? <FolderOpen size={14} className="k-dir" /> : <Folder size={14} className="k-dir" />}
            <span className="grow ellipsis">{node.name}</span>
          </div>
        )}
        {isOpen && node.children?.map((c) => <FileTree key={c.path} node={c} depth={depth + 1} open={open} toggle={toggle} p={p} />)}
      </>
    );
  }
  return (
    <div
      className={`row ${p.selected === node.path ? "selected" : ""} ${node.source ? "" : "dim"}`}
      style={{ paddingLeft: 6 + (depth - 1) * 14 + 14 }}
      onClick={() => p.onSelect(node.path)}
      title={node.path}
    >
      {node.source ? <KindIcon kind="file" /> : <File size={14} />}
      <span className="grow ellipsis">{node.name}</span>
      {node.test && <TestTag />}
      {node.source && <AddButton target={fileTarget(node.path)} keys={p.targetKeys} onAdd={p.onAdd} onRemove={p.onRemove} />}
    </div>
  );
}

function SymbolRows({ symbols, file, depth, p }: { symbols: SymbolNode[]; file: string; depth: number; p: Props }) {
  return (
    <>
      {symbols.map((s) => (
        <div key={`${s.qualified_name}@${s.start_line}`}>
          <div className="row" style={{ paddingLeft: 10 + depth * 14 }} onClick={() => p.onSelect(file, s.start_line)} title={`${s.display}${s.kind === "function" ? " " + s.signature : ""}`}>
            <KindIcon kind={s.kind} />
            <span className="grow ellipsis mono-sm">{s.display}</span>
            <AddButton target={symbolToTarget(s, file)} keys={p.targetKeys} onAdd={p.onAdd} onRemove={p.onRemove} />
          </div>
          {s.children.length > 0 && <SymbolRows symbols={s.children} file={file} depth={depth + 1} p={p} />}
        </div>
      ))}
    </>
  );
}

const STATUS: Record<string, string> = { A: "added", M: "modified", D: "deleted", R: "renamed", C: "copied", T: "type" };

export default function Explorer(p: Props) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult | null>(null);
  const [searching, setSearching] = useState(false);
  const [open, setOpen] = useState<Set<string>>(new Set());
  const [openDiff, setOpenDiff] = useState<Set<string>>(new Set());

  // Open the first two folder levels when a new tree arrives.
  useEffect(() => {
    const next = new Set<string>();
    p.tree?.children?.forEach((c) => {
      if (c.type === "dir") { next.add(c.path); c.children?.forEach((g) => g.type === "dir" && (g.children?.length ?? 0) < 12 && next.add(g.path)); }
    });
    setOpen(next);
  }, [p.tree]);

  useEffect(() => { setOpenDiff(new Set(p.diff?.files.filter((f) => f.symbols.length).map((f) => f.path))); }, [p.diff]);

  // Search bar (requirements 24 and 44), debounced.
  useEffect(() => {
    const q = query.trim();
    if (!q) { setResults(null); return; }
    setSearching(true);
    const timer = setTimeout(() => {
      const commit = p.mode === "diff" ? p.diff?.target ?? "" : "";
      if (p.mode === "diff" && !commit) { setResults({ files: [], symbols: [] }); setSearching(false); return; }
      api.search(p.root, q, commit, p.mode === "diff" ? p.baseCommit : "")
        .then(setResults).catch(() => setResults({ files: [], symbols: [] })).finally(() => setSearching(false));
    }, 220);
    return () => clearTimeout(timer);
  }, [query, p.root, p.mode, p.diff?.target, p.baseCommit]);

  const toggle = (path: string) => setOpen((s) => { const n = new Set(s); n.has(path) ? n.delete(path) : n.add(path); return n; });
  const toggleDiff = (path: string) => setOpenDiff((s) => { const n = new Set(s); n.has(path) ? n.delete(path) : n.add(path); return n; });

  const diffSources = useMemo(() => {
    const files = (p.diff?.files ?? []).filter((f) => f.source && f.status !== "D");
    return { code: files.filter((f) => !f.test).map((f) => f.path), tests: files.filter((f) => f.test).length };
  }, [p.diff]);
  const treeSources = useMemo(() => sourceFiles(p.tree), [p.tree]);

  return (
    <section className="panel explorer">
      <header className="panel-head">
        <h3>{p.mode === "diff" ? "Changed files" : "Project files"}</h3>
        {p.mode === "diff" && p.diff && <span className="count">{p.diff.files.length}</span>}
      </header>
      <div className="search">
        <Search size={15} />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={p.mode === "diff" ? "Search changed files, classes, functions" : "Search source files, classes, functions"}
          spellCheck={false}
        />
        {query && <button className="icon-btn sm" onClick={() => setQuery("")} aria-label="Clear search"><X size={14} /></button>}
      </div>

      <div className="panel-scroll">
        {results ? (
          <>
            {searching && <div className="empty">Searching…</div>}
            {!searching && results.files.length + results.symbols.length === 0 && <div className="empty">Nothing matches "{query}".</div>}
            {results.files.length > 0 && <div className="group-label">Source files</div>}
            {results.files.map((f) => (
              <div key={f.path} className={`row ${p.selected === f.path ? "selected" : ""}`} onClick={() => p.onSelect(f.path)} title={f.path}>
                <KindIcon kind="file" />
                <span className="grow ellipsis">{f.name} <span className="muted">{f.path.slice(0, -f.name.length)}</span></span>
                <AddButton target={fileTarget(f.path)} keys={p.targetKeys} onAdd={p.onAdd} onRemove={p.onRemove} />
              </div>
            ))}
            {results.symbols.length > 0 && <div className="group-label">Classes and functions</div>}
            {results.symbols.map((s) => (
              <div key={`${s.file}|${s.qualified_name}|${s.start_line}`} className="row two-line" onClick={() => p.onSelect(s.file!, s.start_line)} title={`${s.display} ${s.signature}`}>
                <KindIcon kind={s.kind} />
                <span className="grow ellipsis">
                  <span className="mono-sm">{s.display}</span>
                  <span className="muted block ellipsis">{s.file}:{s.start_line}{s.is_definition ? "" : " (declaration)"}</span>
                </span>
                <AddButton target={symbolToTarget(s, s.file!)} keys={p.targetKeys} onAdd={p.onAdd} onRemove={p.onRemove} />
              </div>
            ))}
          </>
        ) : p.loading ? (
          <div className="empty">Loading…</div>
        ) : p.mode === "source" ? (
          p.tree ? (
            <>
              <SelectAll files={treeSources.code} tests={treeSources.tests.length} label="Select all source files" p={p}
                title="Adds every source file of the project (.cpp, .hpp, .c, .h) except test files to the target list. Untick to remove them again." />
              <FileTree node={p.tree} depth={0} open={open} toggle={toggle} p={p} />
            </>
          ) : <div className="empty">Choose a project folder to see its files.</div>
        ) : !p.diff ? (
          <div className="empty">Choose a target commit to see the differences.</div>
        ) : (
          <>
            <SelectAll files={diffSources.code} tests={diffSources.tests} label="Add all differences to the target list" p={p}
              title="Adds every changed source file (.cpp, .hpp, .c, .h) except test files to the target list. Untick to remove them again." />
            {p.diff.files.length === 0 && <div className="empty">No differences between these commits.</div>}
            {p.diff.files.map((f) => {
              const name = f.path.split("/").pop()!;
              const isOpen = openDiff.has(f.path);
              return (
                <div key={f.path}>
                  <div className={`row ${p.selected === f.path ? "selected" : ""} ${f.source ? "" : "dim"}`} onClick={() => p.onSelect(f.path)} title={`${f.path} (${STATUS[f.status] ?? f.status})`}>
                    {f.symbols.length > 0
                      ? <span className="chev" onClick={(e) => { e.stopPropagation(); toggleDiff(f.path); }}>{isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}</span>
                      : <span className="chev" />}
                    <span className={`status s-${f.status}`}>{f.status}</span>
                    <span className="grow ellipsis">{name} <span className="muted">{f.path.slice(0, -name.length)}</span></span>
                    {f.test && <TestTag />}
                    <span className="delta"><b className="plus">+{f.additions}</b> <b className="minus">−{f.deletions}</b></span>
                    {f.source && f.status !== "D" && <AddButton target={fileTarget(f.path)} keys={p.targetKeys} onAdd={p.onAdd} onRemove={p.onRemove} />}
                  </div>
                  {isOpen && <SymbolRows symbols={f.symbols} file={f.path} depth={2} p={p} />}
                </div>
              );
            })}
          </>
        )}
      </div>
    </section>
  );
}
