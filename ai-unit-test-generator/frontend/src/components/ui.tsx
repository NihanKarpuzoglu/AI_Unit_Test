/*
 * File:    frontend/src/components/ui.tsx
 * Project: AI Unit Test Generator
 * Purpose: Small shared building blocks: modal dialog, icon button, symbol
 *          icon, progress bar, toast messages and the read-only/editable
 *          code view (CodeMirror with C/C++ highlighting).
 */
import { useEffect, useMemo, useRef, type ReactNode } from "react";
import CodeMirror, { type ReactCodeMirrorRef } from "@uiw/react-codemirror";
import { cpp } from "@codemirror/lang-cpp";
import type { Extension } from "@codemirror/state";
import { EditorView } from "@codemirror/view";
import { Box, Braces, FileCode2, FunctionSquare, X } from "lucide-react";

export function Modal(props: {
  title: string; onClose: () => void; children: ReactNode; footer?: ReactNode; wide?: boolean; icon?: ReactNode;
}) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && props.onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [props.onClose]);
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && props.onClose()}>
      <div className={`modal ${props.wide ? "wide" : ""}`} role="dialog" aria-modal="true" aria-label={props.title}>
        <header className="modal-head">
          <h2>{props.icon}{props.title}</h2>
          <button className="icon-btn" onClick={props.onClose} aria-label="Close"><X size={18} /></button>
        </header>
        <div className="modal-body">{props.children}</div>
        {props.footer && <footer className="modal-foot">{props.footer}</footer>}
      </div>
    </div>
  );
}

export function KindIcon({ kind, size = 14 }: { kind: string; size?: number }) {
  if (kind === "file") return <FileCode2 size={size} className="k-file" />;
  if (kind === "class") return <Box size={size} className="k-class" />;
  if (kind === "namespace") return <Braces size={size} className="k-ns" />;
  return <FunctionSquare size={size} className="k-func" />;
}

export function Meter({ value, goal, met }: { value: number; goal?: number; met?: boolean }) {
  return (
    <div className="meter" title={goal !== undefined ? `Goal ${goal}%` : undefined}>
      <div className={`meter-fill ${met === undefined ? "" : met ? "ok" : "warn"}`} style={{ width: `${Math.min(100, value)}%` }} />
      {goal !== undefined && <div className="meter-goal" style={{ left: `${Math.min(100, goal)}%` }} />}
    </div>
  );
}

export interface Toast { id: number; kind: "ok" | "error" | "info"; text: string }

export function Toasts({ toasts, dismiss }: { toasts: Toast[]; dismiss: (id: number) => void }) {
  return (
    <div className="toasts">
      {toasts.map((t) => (
        <div key={t.id} className={`toast ${t.kind}`} onClick={() => dismiss(t.id)}>{t.text}</div>
      ))}
    </div>
  );
}

const baseTheme = EditorView.theme({
  "&": { height: "100%", fontSize: "12.5px" },
  ".cm-scroller": { fontFamily: "var(--mono)", lineHeight: "1.55" },
  ".cm-gutters": { border: "none" },
});

const scrollTo = (pos: number) => EditorView.scrollIntoView(pos, { y: "start", yMargin: 60 });

/** Puts the cursor on ``line`` and scrolls it into view. Returns the position
 *  when the editor is hidden (a collapsed section): it cannot scroll then,
 *  so the caller repeats the scroll once the editor is shown again. */
function scrollToLine(view: EditorView, line: number | undefined): number | null {
  if (!line) return null;
  const n = Math.max(1, Math.min(line, view.state.doc.lines));
  const pos = view.state.doc.line(n).from;
  view.dispatch({ selection: { anchor: pos }, effects: scrollTo(pos) });
  return view.scrollDOM.clientHeight === 0 ? pos : null;
}

/** Code viewer / editor. ``line`` scrolls the given 1-based line into view
 *  and puts the cursor there (a new ``lineTick`` repeats the jump to the same
 *  line); ``extra`` adds CodeMirror extensions (e.g. coverage line colours). */
export function Code(props: {
  value: string; dark: boolean; editable?: boolean; onChange?: (v: string) => void; line?: number; lineTick?: number;
  extra?: Extension[];
}) {
  const ref = useRef<ReactCodeMirrorRef>(null);
  const lineRef = useRef(props.line);
  lineRef.current = props.line;
  const jumpKey = `${props.line ?? 0}:${props.lineTick ?? 0}`;
  const jumpKeyRef = useRef(jumpKey);
  jumpKeyRef.current = jumpKey;
  // The jump last carried out. A jump happens only when a line is newly asked
  // for, never because the text changed: in the editable test editor every
  // keystroke changes the text, and repeating the jump pulled the cursor back
  // to the selected test while the user typed. A jump asked for while the
  // document is still empty waits until the text arrives.
  const done = useRef("");
  // Position of a jump made while the editor was hidden, scrolled to as soon
  // as the editor has a size again (the ResizeObserver below).
  const pending = useRef<number | null>(null);
  const observer = useRef<ResizeObserver | null>(null);
  useEffect(() => () => observer.current?.disconnect(), []);
  const jump = (view: EditorView, line: number | undefined) => { pending.current = scrollToLine(view, line); };
  const extensions = useMemo(() => [cpp(), baseTheme, EditorView.lineWrapping, ...(props.extra ?? [])], [props.extra]);
  useEffect(() => {
    const view = ref.current?.view;
    if (!view || !props.line || done.current === jumpKey || view.state.doc.length === 0) return;
    done.current = jumpKey;
    jump(view, props.line);
  }, [jumpKey, props.value]);
  return (
    <CodeMirror
      ref={ref}
      value={props.value}
      height="100%"
      theme={props.dark ? "dark" : "light"}
      extensions={extensions}
      editable={!!props.editable}
      readOnly={!props.editable}
      onChange={props.onChange}
      onCreateEditor={(view) => {
        observer.current?.disconnect();
        observer.current = new ResizeObserver(() => {
          const pos = pending.current;
          if (pos === null || view.scrollDOM.clientHeight === 0) return;
          pending.current = null;
          view.dispatch({ effects: scrollTo(Math.min(pos, view.state.doc.length)) });
        });
        observer.current.observe(view.dom);
        requestAnimationFrame(() => {
          // Scroll again once the new editor is laid out; this counts as the jump.
          done.current = jumpKeyRef.current;
          jump(view, lineRef.current);
        });
      }}
      basicSetup={{ foldGutter: true, highlightActiveLine: !!props.editable, highlightActiveLineGutter: !!props.editable }}
      className="code"
    />
  );
}
