/*
 * File:    frontend/src/components/CoverageView.tsx
 * Project: AI Unit Test Generator
 * Purpose: "Target code" section of the preview page. Shows the source of
 *          every target file with gcov line coverage: a hit-count gutter and
 *          line colours for "covered by the selected test", "covered by
 *          other tests" and "not covered". Selecting a test case on the
 *          Tests tab scrolls here to the first line that test covers.
 */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { RangeSetBuilder, StateField, type Extension } from "@codemirror/state";
import { Decoration, EditorView, GutterMarker, gutter, type DecorationSet } from "@codemirror/view";
import { FileCode2, X } from "lucide-react";
import type { CoverageFile, TestCase } from "../types";
import { Code } from "./ui";

export interface CoverageJump { file: string; line: number; tick: number }

class CountMarker extends GutterMarker {
  constructor(readonly text: string, readonly cls: string) { super(); }
  eq(other: CountMarker) { return other.text === this.text && other.cls === this.cls; }
  toDOM() {
    const el = document.createElement("span");
    el.className = this.cls;
    el.textContent = this.text;
    return el;
  }
}

const fmtCount = (c: number) => (c >= 10000 ? `${Math.round(c / 1000)}k` : c >= 1000 ? `${(c / 1000).toFixed(1)}k` : `${c}`);

/** Line colours + hit-count gutter for one file. */
function coverageExtension(lines: Record<string, number>, selected: Set<number> | null): Extension[] {
  const kind = (n: number, c: number) => (c === 0 ? "miss" : selected?.has(n) ? "sel" : "hit");
  const build = (doc: EditorView["state"]["doc"]): DecorationSet => {
    const b = new RangeSetBuilder<Decoration>();
    const nums = Object.keys(lines).map(Number).filter((n) => n >= 1 && n <= doc.lines).sort((a, b2) => a - b2);
    for (const n of nums) {
      b.add(doc.line(n).from, doc.line(n).from, Decoration.line({ class: `cov-${kind(n, lines[String(n)])}` }));
    }
    return b.finish();
  };
  const field = StateField.define<DecorationSet>({
    create: (state) => build(state.doc),
    update: (deco, tr) => (tr.docChanged ? build(tr.state.doc) : deco),
    provide: (f) => EditorView.decorations.from(f),
  });
  const counts = gutter({
    class: "cm-cov-gutter",
    lineMarker(view, block) {
      const n = view.state.doc.lineAt(block.from).number;
      const c = lines[String(n)];
      return c === undefined ? null : new CountMarker(c === 0 ? "0" : `${fmtCount(c)}×`, `cov-count ${kind(n, c)}`);
    },
    initialSpacer: () => new CountMarker("999×", "cov-count"),
  });
  return [field, counts];
}

/** [3,4,5,9] -> "3-5, 9" */
export function ranges(lines: number[]): string {
  const out: string[] = [];
  let start = lines[0], prev = lines[0];
  for (let i = 1; i <= lines.length; i++) {
    const n = lines[i];
    if (n === prev + 1) { prev = n; continue; }
    out.push(start === prev ? `${start}` : `${start}-${prev}`);
    start = prev = n;
  }
  return out.join(", ");
}

const base = (p: string) => p.split("/").pop() ?? p;
const stem = (p: string) => base(p).replace(/\.[^.]+$/, "").toLowerCase();

/** Where to jump for a test: the target file named like its test file or
 *  suite (test_bank.cpp -> bank.cpp), otherwise the file with most of its
 *  lines; the first line it covers there. */
export function firstCovered(c: TestCase, files: CoverageFile[]): { file: string; line: number } | null {
  const covered = files.filter((f) => (c.covers?.[f.file]?.length ?? 0) > 0);
  if (covered.length === 0) return null;
  const hint = `${c.file} ${c.suite}`.toLowerCase().replace(/[^a-z0-9]/g, "");
  const named = covered.find((f) => { const s = stem(f.file).replace(/[^a-z0-9]/g, ""); return s.length > 1 && hint.includes(s); });
  const best = named ?? covered.reduce((a, b) => ((c.covers![b.file].length > c.covers![a.file].length) ? b : a));
  return { file: best.file, line: c.covers![best.file][0] };
}

export default function CoverageView(props: {
  files: CoverageFile[]; selected: TestCase | null; jump: CoverageJump | null; perTestComplete: boolean;
  dark: boolean; onClear: () => void;
  /** Extra class of the section (the preview page hides it while collapsed). */
  className?: string;
  /** Buttons at the right end of the header (the collapse button). */
  actions?: ReactNode;
}) {
  const { files, selected } = props;
  const [active, setActive] = useState(files[0]?.file ?? "");
  const [line, setLine] = useState<{ n: number; tick: number }>({ n: 0, tick: 0 });

  useEffect(() => { if (!files.some((f) => f.file === active)) setActive(files[0]?.file ?? ""); }, [files]);
  useEffect(() => {
    if (!props.jump) return;
    setActive(props.jump.file);
    setLine({ n: props.jump.line, tick: props.jump.tick });
  }, [props.jump]);

  const file = files.find((f) => f.file === active);
  const selLines = useMemo(() => (selected?.covers ? new Set(selected.covers[active] ?? []) : null), [selected, active]);
  const extra = useMemo(() => (file ? coverageExtension(file.lines, selLines) : []), [file, selLines]);
  const selTotal = selected?.covers ? Object.values(selected.covers).reduce((s, l) => s + l.length, 0) : 0;
  const goTo = (f: string, n: number) => { setActive(f); setLine({ n, tick: Date.now() }); };

  return (
    <section className={`panel source-cov ${props.className ?? ""}`}>
      <header className="panel-head tabs-head">
        <span className="panel-title"><FileCode2 size={14} /> Target code</span>
        {files.map((f) => (
          <button key={f.file} className={`tab ${active === f.file ? "active" : ""}`} onClick={() => setActive(f.file)} title={f.file}>
            {base(f.file)} <span className={`count ${f.percent < 100 ? "" : "ok"}`}>{f.percent}%</span>
            {selected?.covers?.[f.file]?.length ? <span className="dot sel" title="The selected test covers lines in this file" /> : null}
          </button>
        ))}
        <span className="grow" />
        {props.actions}
      </header>
      <div className="cov-legend small">
        <span><i className="swatch sel" /> Covered by selected test</span>
        <span><i className="swatch hit" /> {selected ? "Covered by other tests" : "Covered"}</span>
        <span><i className="swatch miss" /> Not covered</span>
        <span className="muted">Gutter: times each line ran (all tests)</span>
      </div>
      <div className="editor-body">
        {file?.source
          ? <Code key={file.file} value={file.source} dark={props.dark} extra={extra} line={line.n} lineTick={line.tick} />
          : <div className="empty">{files.length === 0 ? "No target lines were measured. See the Build tab." : "The source of this file is not available."}</div>}
      </div>
      <div className="editor-foot small cov-foot">
        {!selected && <span className="muted">Click a test case on the Tests tab to highlight the lines it covers.</span>}
        {selected && (
          <>
            <span className="sel-name mono-sm ellipsis" title={`${selected.suite}.${selected.name}`}><b>{selected.suite}.{selected.name}</b></span>
            {selected.covers === undefined || selected.covers === null
              ? <span className="muted">{props.perTestComplete ? "Coverage of this test was not measured." : "Not measured: the per-test coverage limit was reached."}</span>
              : selTotal === 0
                ? <span className="muted">covers no target lines{selected.status === "failed" ? " (it failed or crashed before reaching them)" : ""}.</span>
                : <>
                    <span className="muted">covers {selTotal} target line{selTotal === 1 ? "" : "s"}:</span>
                    {Object.entries(selected.covers).map(([f, ls]) => (
                      <button key={f} className="link-btn mono-sm" onClick={() => goTo(f, ls[0])} title={`Show ${f}`}>{base(f)}: {ranges(ls)}</button>
                    ))}
                  </>}
            <span className="grow" />
            <button className="icon-btn" onClick={props.onClear} title="Clear the selection" aria-label="Clear the selection"><X size={14} /></button>
          </>
        )}
      </div>
    </section>
  );
}
