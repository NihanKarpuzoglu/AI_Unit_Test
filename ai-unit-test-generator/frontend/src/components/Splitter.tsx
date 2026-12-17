/*
 * File:    frontend/src/components/Splitter.tsx
 * Project: AI Unit Test Generator
 * Purpose: Resizable and collapsible columns on every page. The user drags
 *          the border between two columns (a "col-resize" cursor appears on
 *          it): the column on one side grows by exactly what its neighbour on
 *          the other side loses, all other columns keep their width.
 *          ``Splitter`` is the handle at the contact point of two columns;
 *          ``useColumns`` keeps the widths of one layout and which of its
 *          columns are collapsed (folded into a narrow ``CollapsedStrip``,
 *          opened again by clicking it). Widths and collapsed columns are kept
 *          in memory only: they survive jumps between pages, but a restart or
 *          another project (``forgetColumnWidths``) starts from the default.
 *          Double-click a handle to return to the default widths.
 */
import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { FoldHorizontal, UnfoldHorizontal } from "lucide-react";

/** Pixels per arrow key press when a handle has the keyboard focus. */
const KEY_STEP = 24;
/** Width (px) of a collapsed column. Keep in step with .strip in styles.css. */
export const STRIP_WIDTH = 34;

export interface SplitterProps {
  onStart: () => void;            // remember the widths at the start of a drag
  onMove: (dx: number) => void;   // pointer moved dx pixels from the start (right = positive)
  onReset: () => void;            // back to the default widths
  disabled?: boolean;             // nothing to resize here (collapsed columns on one side)
}

export function Splitter({ onStart, onMove, onReset, disabled, className = "", style }: SplitterProps & { className?: string; style?: CSSProperties }) {
  const el = useRef<HTMLDivElement>(null);
  const startX = useRef<number | null>(null);
  const end = () => {
    if (startX.current === null) return;
    startX.current = null;
    el.current?.classList.remove("dragging");
    document.body.classList.remove("col-resizing");
  };
  const down = (e: PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.preventDefault();                                  // no text selection while dragging
    try { e.currentTarget.setPointerCapture(e.pointerId); } // keep receiving moves over editors
    catch { /* pointer already gone: the drag still works while over the handle */ }
    startX.current = e.clientX;
    e.currentTarget.classList.add("dragging");
    document.body.classList.add("col-resizing");         // col-resize cursor everywhere during the drag
    onStart();
  };
  const move = (e: PointerEvent<HTMLDivElement>) => {
    if (startX.current !== null) onMove(e.clientX - startX.current);
  };
  const key = (e: KeyboardEvent<HTMLDivElement>) => {
    const dx = e.key === "ArrowLeft" ? -KEY_STEP : e.key === "ArrowRight" ? KEY_STEP : 0;
    if (!dx) return;
    e.preventDefault();
    onStart();
    onMove(dx);
  };
  useEffect(() => end, []);                              // unmounted mid-drag: restore the cursor
  useEffect(() => { if (disabled) end(); }, [disabled]);
  if (disabled) return <div ref={el} className={`splitter off ${className}`} style={style} aria-hidden="true" />;
  return (
    <div ref={el} className={`splitter ${className}`} style={style} role="separator" aria-orientation="vertical" tabIndex={0}
      title="Drag to change the width of the columns. Double-click to reset."
      onPointerDown={down} onPointerMove={move} onPointerUp={end} onPointerCancel={end} onLostPointerCapture={end}
      onDoubleClick={onReset} onKeyDown={key} />
  );
}

/** Button at the right end of a section's header: folds the section into a strip. */
export function CollapseButton({ label, onClick, disabled }: { label: string; onClick: () => void; disabled?: boolean }) {
  return (
    <button className="icon-btn sm collapse-btn" onClick={onClick} disabled={disabled} aria-expanded="true" aria-label={`Collapse ${label}`}
      title={disabled ? "The last open section cannot be collapsed" : `Collapse ${label} to make room for the other sections`}>
      <FoldHorizontal size={15} />
    </button>
  );
}

/** A collapsed section: a narrow strip with its name. Clicking it opens the section again. */
export function CollapsedStrip({ label, detail, onExpand }: { label: string; detail?: ReactNode; onExpand: () => void }) {
  return (
    <button className="panel strip" onClick={onExpand} aria-expanded="false" aria-label={`Expand ${label}`} title={`Expand ${label}`}>
      <UnfoldHorizontal size={15} />
      <span className="strip-label">{label}{detail ? <span className="muted"> · {detail}</span> : null}</span>
    </button>
  );
}

/** Measures the current pixel width of every column of a layout. */
export type Measure = (el: HTMLElement, sizes: number[] | null) => number[];

/** For a CSS grid whose column tracks alternate with splitter tracks
 *  (column, splitter, column, ...): the used widths of the column tracks. */
export const gridColumns: Measure = (el) =>
  (getComputedStyle(el).gridTemplateColumns.match(/[\d.]+px/g) ?? []).map(parseFloat).filter((_, i) => i % 2 === 0);

// Layout state the user changed in this session (column widths, collapsed
// sections), by name. Pages unmount when the user jumps between steps; this
// keeps their layout. Deliberately not saved to disk: a new start begins
// with the defaults.
const remembered = new Map<string, unknown>();
const resetListeners = new Set<() => void>();

/** Back to the default layout everywhere (called when another project is opened). */
export function forgetColumnWidths(): void {
  remembered.clear();
  resetListeners.forEach((reset) => reset());
}

/** A piece of layout state kept like the column widths: for this session
 *  only, across page jumps, back to ``initial`` when another project opens. */
export function useLayoutState<V>(key: string, initial: V): [V, (v: V) => void] {
  const [value, setValue] = useState<V>(() => (remembered.has(key) ? (remembered.get(key) as V) : initial));
  const first = useRef(initial);
  useEffect(() => { remembered.set(key, value); }, [key, value]);
  useEffect(() => {
    const reset = () => setValue(first.current);
    resetListeners.add(reset);
    return () => { resetListeners.delete(reset); };
  }, []);
  return [value, setValue];
}

const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);

/**
 * Column widths of one layout. ``sizes`` is null until the user drags a
 * handle (the stylesheet's default layout applies); afterwards it holds the
 * columns' widths at the end of the drag, used as flex factors so the
 * columns keep their proportions when the window is resized.
 * ``mins`` are the smallest widths (px) a drag may leave each column.
 * ``defaults`` are the flex factors of the stylesheet's default layout; they
 * are used when a column is collapsed before any drag.
 * A collapsed column becomes a STRIP_WIDTH track and keeps its factor, so it
 * gets its old share back when it is opened. A handle moves the nearest open
 * column on each side of it; with no open column on one side it is disabled.
 */
export function useColumns<T extends HTMLElement = HTMLDivElement>(name: string, mins: number[], measure: Measure = gridColumns, defaults?: number[]) {
  const [stored, setSizes] = useLayoutState<number[] | null>(name, null);
  const [storedCollapsed, setCollapsedAll] = useLayoutState<boolean[]>(`${name}:collapsed`, []);
  const sizes = stored && stored.length === mins.length ? stored : null;
  const collapsed = mins.map((_, i) => storedCollapsed[i] === true);
  const anyCollapsed = collapsed.some(Boolean);
  const factors = sizes ?? (defaults && defaults.length === mins.length ? defaults : mins.map(() => 1));
  const ref = useRef<T>(null);
  const start = useRef<{ px: number[]; prev: number[]; scale: number }>({ px: [], prev: [], scale: 1 });

  /** Nearest open column at or left of ``i`` (step -1) or right of it (step +1), or -1. */
  const openNear = (i: number, step: number) => {
    for (let k = i; k >= 0 && k < mins.length; k += step) if (!collapsed[k]) return k;
    return -1;
  };

  /** Handle between column ``i`` and column ``i + 1``. */
  const splitter = (i: number): SplitterProps => {
    const left = openNear(i, -1), right = openNear(i + 1, 1);
    return {
      disabled: left < 0 || right < 0,
      onStart: () => {
        const px = ref.current ? measure(ref.current, sizes) : [];
        // Factors before the drag: the measured widths, unless a collapsed
        // column holds a factor of its own. The open columns' new widths are
        // scaled into those factors so a collapsed column keeps its share.
        const prev = sizes ?? (anyCollapsed ? factors : px);
        const open = px.map((_, k) => k).filter((k) => !collapsed[k]);
        const scale = sum(open.map((k) => prev[k])) / sum(open.map((k) => px[k])) || 1;
        start.current = { px, prev, scale };
      },
      onMove: (dx) => {
        const { px, prev, scale } = start.current;
        if (px.length !== mins.length || left < 0 || right < 0) return;
        // Dragging right widens the left column and narrows the right one by
        // the same amount (and the other way round), down to their minimum.
        const lo = mins[left] - px[left], hi = px[right] - mins[right];
        if (lo > hi) return;
        const d = Math.max(lo, Math.min(hi, dx));
        const next = [...px];
        next[left] += d;
        next[right] -= d;
        setSizes(prev.map((p, k) => (collapsed[k] ? p : next[k] * scale)));
      },
      onReset: () => setSizes(null),
    };
  };

  /** Whether column ``i`` may be collapsed: one column always stays open. */
  const canCollapse = (i: number) => !collapsed[i] && collapsed.filter((c) => !c).length > 1;
  const setCollapsed = (i: number, on: boolean) => {
    if (on && !canCollapse(i)) return;
    setCollapsedAll(collapsed.map((c, k) => (k === i ? on : c)));
  };

  /** Inline grid-template-columns for a grid layout (``gutter`` = splitter track width). */
  const gridStyle = (gutter: string): CSSProperties | undefined =>
    sizes || anyCollapsed
      ? { gridTemplateColumns: factors.map((s, i) => (collapsed[i] ? `${STRIP_WIDTH}px` : `minmax(${mins[i]}px, ${s}fr)`)).join(` ${gutter} `) }
      : undefined;

  return { ref, sizes, splitter, gridStyle, collapsed, canCollapse, setCollapsed };
}
