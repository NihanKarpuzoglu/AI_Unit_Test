/*
 * File:    frontend/src/components/Viewer.tsx
 * Project: AI Unit Test Generator
 * Purpose: Centre panel. Shows the content of the clicked file with an
 *          outline of its classes and functions (source code based option)
 *          or the base and target commit side by side with the differences
 *          highlighted (difference based option). The border between the
 *          code and the outline, and between the base and target halves,
 *          can be dragged.
 */
import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";
import { Check, FileSearch, Plus } from "lucide-react";
import { api, type FileData } from "../api";
import type { DiffFile, DiffResult, DiffRow, SymbolNode, Target } from "../types";
import { fileTarget, symbolToTarget, targetKey } from "../types";
import { Splitter, useColumns, type Measure, type SplitterProps } from "./Splitter";
import { Code, KindIcon } from "./ui";

/** Width of a line number column of the difference view (matches .diff col.c-no). */
const NO_WIDTH = 46;
/** Share of the width the base (left) half of the difference view takes. */
const leftShare = (sizes: number[] | null) => (sizes ? sizes[0] / (sizes[0] + sizes[1]) : 0.5);
/** Widths of the base and target halves (line numbers included). */
const measureDiff: Measure = (el, sizes) => {
  const w = el.clientWidth, f = leftShare(sizes);
  return [w * f, w * (1 - f)];
};

interface Props {
  root: string;
  mode: "source" | "diff";
  path: string;
  line?: number;
  lineTick: number;
  diff: DiffResult | null;
  baseCommit: string;
  dark: boolean;
  targetKeys: Set<string>;
  onAdd: (t: Target[]) => void;
  onRemove: (t: Target[]) => void;
  onJump: (line: number) => void;
}

function Outline({ symbols, file, p, depth = 0 }: { symbols: SymbolNode[]; file: string; p: Props; depth?: number }) {
  return (
    <>
      {symbols.map((s) => {
        const target = s.kind === "namespace" ? null : symbolToTarget(s, file);
        const added = target ? p.targetKeys.has(targetKey(target)) : false;
        return (
          <div key={`${s.qualified_name}@${s.start_line}`}>
            <div className="row" style={{ paddingLeft: 8 + depth * 13 }} onClick={() => p.onJump(s.start_line)} title={`${s.display}${s.kind === "function" ? " " + s.signature : ""} - line ${s.start_line}`}>
              <KindIcon kind={s.kind} />
              <span className={`grow ellipsis mono-sm ${s.is_definition ? "" : "decl"}`}>{s.kind === "namespace" ? s.name : s.kind === "function" ? `${s.name}()` : s.name}</span>
              {target && (
                <button className={`add-btn ${added ? "added" : ""}`} title={added ? "Remove from the target list" : `Add ${s.display} to the target list`}
                  onClick={(e) => { e.stopPropagation(); added ? p.onRemove([target]) : p.onAdd([target]); }}>
                  {added ? <Check size={13} /> : <Plus size={13} />}
                </button>
              )}
            </div>
            {s.children.length > 0 && <Outline symbols={s.children} file={file} p={p} depth={depth + 1} />}
          </div>
        );
      })}
    </>
  );
}

function DiffTable({ rows, line, lineTick, share, inner, splitter }: {
  rows: DiffRow[]; line?: number; lineTick: number; share: number; inner: RefObject<HTMLDivElement>; splitter: SplitterProps;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const target = line ? el.querySelector(`[data-rn="${line}"]`) : el.querySelector(".d-add, .d-del, .d-chg");
    if (target) (target as HTMLElement).scrollIntoView({ block: line ? "start" : "center" });
    else el.scrollTop = 0;
  }, [rows, line, lineTick]);
  // Code column widths in px: Chrome treats calc(% - px) on table columns as
  // "auto" (an even split), so the table's width is measured instead.
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const el = inner.current;
    if (!el) return;
    setWidth(el.clientWidth);   // before the first paint: no flash of an even split
    const observer = new ResizeObserver(() => setWidth(el.clientWidth));
    observer.observe(el);
    return () => observer.disconnect();
  }, [inner]);
  const left = width ? Math.max(0, Math.round(share * width) - NO_WIDTH) : 0;
  const right = width ? Math.max(0, width - 2 * NO_WIDTH - left) : 0;
  return (
    <div className="diff" ref={ref}>
      <div className="diff-inner" ref={inner}>
      <Splitter {...splitter} className="diff-split" style={{ left: `${share * 100}%` }} />
      <table>
        <colgroup>
          <col className="c-no" /><col style={width ? { width: left } : undefined} />
          <col className="c-no" /><col style={width ? { width: right } : undefined} />
        </colgroup>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className={`d-${r.t}`} data-rn={r.rn ?? undefined}>
              <td className="no">{r.ln ?? ""}</td>
              <td className={`code-cell dl ${r.ln === null ? "blank" : ""}`}>{r.l}</td>
              <td className="no">{r.rn ?? ""}</td>
              <td className={`code-cell dr ${r.rn === null ? "blank" : ""}`}>{r.r}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
  );
}

export default function Viewer(p: Props) {
  const [file, setFile] = useState<FileData | null>(null);
  const [rows, setRows] = useState<DiffRow[] | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const outlineCols = useColumns("outline", [200, 140]);          // code | classes and functions
  const diffCols = useColumns("diff", [140, 140], measureDiff);   // base | target
  const share = leftShare(diffCols.sizes);
  const diffFile: DiffFile | undefined = p.mode === "diff" ? p.diff?.files.find((f) => f.path === p.path) : undefined;

  useEffect(() => {
    setFile(null); setRows(null); setError("");
    if (!p.path) return;
    let stale = false;
    setLoading(true);
    const done = () => { if (!stale) setLoading(false); };
    if (p.mode === "source") {
      api.file(p.root, p.path).then((f) => !stale && setFile(f)).catch((e: Error) => !stale && setError(e.message)).finally(done);
    } else if (p.diff && diffFile) {
      api.fileDiff(p.root, p.diff.target, p.baseCommit, p.path, diffFile.old_path)
        .then((d) => !stale && setRows(d.rows)).catch((e: Error) => !stale && setError(e.message)).finally(done);
    } else setLoading(false);
    return () => { stale = true; };
  }, [p.root, p.path, p.mode, p.diff?.target, p.diff?.base, p.baseCommit]);

  if (!p.path) {
    return (
      <section className="panel viewer">
        <div className="placeholder">
          <FileSearch size={40} strokeWidth={1.3} />
          <p>{p.mode === "diff" ? "Click a changed file to compare the base and target commit side by side." : "Click a file to view its content, classes and functions."}</p>
        </div>
      </section>
    );
  }

  const isSource = p.mode === "source" ? !!file?.source : !!diffFile?.source && diffFile?.status !== "D";
  const symbols = p.mode === "source" ? file?.symbols ?? [] : diffFile?.symbols ?? [];
  const ft = fileTarget(p.path);
  const fileAdded = p.targetKeys.has(targetKey(ft));

  return (
    <section className="panel viewer">
      <header className="panel-head">
        <KindIcon kind="file" size={15} />
        <h3 className="mono ellipsis" title={p.path}>{p.path}</h3>
        <span className="grow" />
        {isSource && (
          <button className={`btn sm ${fileAdded ? "" : "primary"}`} onClick={() => (fileAdded ? p.onRemove([ft]) : p.onAdd([ft]))}>
            {fileAdded ? <><Check size={14} /> File in target list</> : <><Plus size={14} /> Add file to targets</>}
          </button>
        )}
      </header>
      {p.mode === "diff" && p.diff && (
        <div className="diff-head" style={{ gridTemplateColumns: `${share}fr ${1 - share}fr` }}>
          <div><span className="tag base">Base</span> <code>{p.diff.base_is_empty ? "(empty)" : p.diff.base.slice(0, 10)}</code>{p.diff.base_is_default && <span className="muted"> previous commit</span>}</div>
          <div><span className="tag target">Target</span> <code>{p.diff.target.slice(0, 10)}</code></div>
        </div>
      )}
      <div className={`viewer-body ${symbols.length > 0 ? "with-outline" : ""}`} ref={outlineCols.ref}
        style={symbols.length > 0 ? outlineCols.gridStyle("1px") : undefined}>
        <div className="viewer-main">
          {loading && <div className="empty">Loading…</div>}
          {error && <div className="notice error">{error}</div>}
          {p.mode === "source" && file && (file.binary
            ? <div className="empty">This file is binary or too large to show.</div>
            : <Code value={file.content ?? ""} dark={p.dark} line={p.line} lineTick={p.lineTick} />)}
          {p.mode === "diff" && rows && (
            <DiffTable rows={rows} line={p.line} lineTick={p.lineTick} share={share} inner={diffCols.ref} splitter={diffCols.splitter(0)} />
          )}
        </div>
        {symbols.length > 0 && <Splitter {...outlineCols.splitter(0)} className="line-split" />}
        {symbols.length > 0 && (
          <aside className="outline">
            <div className="group-label">{p.mode === "diff" ? "Changed classes and functions" : "Classes and functions"}</div>
            <Outline symbols={symbols} file={p.path} p={p} />
          </aside>
        )}
      </div>
    </section>
  );
}
