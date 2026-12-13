/*
 * File:    frontend/src/components/Splitter.tsx
 * Project: AI Unit Test Generator
 * Purpose: Resizable columns on every page. The user drags the border
 *          between two columns (a "col-resize" cursor appears on it): the
 *          column on one side grows by exactly what its neighbour on the
 *          other side loses, all other columns keep their width.
 *          ``Splitter`` is the handle at the contact point of two columns;
 *          ``useColumns`` keeps the widths of one layout. Widths are kept in
 *          memory only: they survive jumps between pages, but a restart or
 *          another project (``forgetColumnWidths``) starts from the default.
 *          Double-click a handle to return to the default.
 */
import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from "react";

/** Pixels per arrow key press when a handle has the keyboard focus. */
const KEY_STEP = 24;

export interface SplitterProps {
  onStart: () => void;            // remember the widths at the start of a drag
  onMove: (dx: number) => void;   // pointer moved dx pixels from the start (right = positive)
  onReset: () => void;            // back to the default widths
}

export function Splitter({ onStart, onMove, onReset, className = "", style }: SplitterProps & { className?: string; style?: CSSProperties }) {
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
  return (
    <div ref={el} className={`splitter ${className}`} style={style} role="separator" aria-orientation="vertical" tabIndex={0}
      title="Drag to change the width of the columns. Double-click to reset."
      onPointerDown={down} onPointerMove={move} onPointerUp={end} onPointerCancel={end} onLostPointerCapture={end}
      onDoubleClick={onReset} onKeyDown={key} />
  );
}

/** Measures the current pixel width of every column of a layout. */
export type Measure = (el: HTMLElement, sizes: number[] | null) => number[];

/** For a CSS grid whose column tracks alternate with splitter tracks
 *  (column, splitter, column, ...): the used widths of the column tracks. */
export const gridColumns: Measure = (el) =>
  (getComputedStyle(el).gridTemplateColumns.match(/[\d.]+px/g) ?? []).map(parseFloat).filter((_, i) => i % 2 === 0);

// Widths of every layout the user changed in this session, by layout name.
// Pages unmount when the user jumps between steps; this keeps their widths.
// Deliberately not saved to disk: a new start begins with the defaults.
const remembered = new Map<string, number[]>();
const resetListeners = new Set<() => void>();

/** Back to the default widths everywhere (called when another project is opened). */
export function forgetColumnWidths(): void {
  remembered.clear();
  resetListeners.forEach((reset) => reset());
}

/**
 * Column widths of one layout. ``sizes`` is null until the user drags a
 * handle (the stylesheet's default layout applies); afterwards it holds the
 * columns' pixel widths at the end of the drag, used as flex factors so the
 * columns keep their proportions when the window is resized.
 * ``mins`` are the smallest widths (px) a drag may leave each column.
 */
export function useColumns<T extends HTMLElement = HTMLDivElement>(name: string, mins: number[], measure: Measure = gridColumns) {
  const [sizes, setSizes] = useState<number[] | null>(() => {
    const kept = remembered.get(name);
    return kept && kept.length === mins.length ? kept : null;
  });
  const ref = useRef<T>(null);
  const start = useRef<number[]>([]);

  useEffect(() => {
    if (sizes) remembered.set(name, sizes);
    else remembered.delete(name);
  }, [name, sizes]);
  useEffect(() => {
    const reset = () => setSizes(null);
    resetListeners.add(reset);
    return () => { resetListeners.delete(reset); };
  }, []);

  /** Handle between column ``i`` and column ``i + 1``. */
  const splitter = (i: number): SplitterProps => ({
    onStart: () => { start.current = ref.current ? measure(ref.current, sizes) : []; },
    onMove: (dx) => {
      const s = start.current;
      if (s.length !== mins.length || i + 1 >= s.length) return;
      // Dragging right widens the left column and narrows the right one by
      // the same amount (and the other way round), down to their minimum.
      const lo = mins[i] - s[i], hi = s[i + 1] - mins[i + 1];
      if (lo > hi) return;
      const d = Math.max(lo, Math.min(hi, dx));
      const next = [...s];
      next[i] += d;
      next[i + 1] -= d;
      setSizes(next);
    },
    onReset: () => setSizes(null),
  });

  /** Inline grid-template-columns for a grid layout (``gutter`` = splitter track width). */
  const gridStyle = (gutter: string): CSSProperties | undefined =>
    sizes ? { gridTemplateColumns: sizes.map((s, i) => `minmax(${mins[i]}px, ${s}fr)`).join(` ${gutter} `) } : undefined;

  return { ref, sizes, splitter, gridStyle };
}

/** True while the media query matches (follows window resizes). */
export function useMediaQuery(query: string): boolean {
  const [match, setMatch] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const update = () => setMatch(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, [query]);
  return match;
}
