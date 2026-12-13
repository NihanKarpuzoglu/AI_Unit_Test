/*
 * File:    frontend/src/components/ProgressView.tsx
 * Project: AI Unit Test Generator
 * Purpose: Shown while the AI writes tests and the tool builds, runs and
 *          measures them. Results stay hidden until the job has finished.
 *          Reopened later (the "Generate" step in the top bar) it shows the
 *          rounds and the log of the last generation.
 */
import { useEffect, useRef } from "react";
import { AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, Loader2, Square } from "lucide-react";
import type { JobState } from "../types";

export default function ProgressView(props: {
  job: JobState; log: JobState["log"]; goals: { pass: number; coverage: number }; onCancel: () => void; onBack: () => void;
  onPreview?: () => void;   // set when the generation finished with a result
}) {
  const { job } = props;
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [props.log.length]);
  const running = job.status === "running";
  const finished = job.status === "done";
  const total = job.max_rounds + 1;
  return (
    <div className="progress-page">
      <div className="progress-card">
        <div className="progress-top">
          {running ? <Loader2 size={26} className="spin accent" />
            : finished ? <CheckCircle2 size={26} className="ok-ic" /> : <AlertTriangle size={26} className="warn-ic" />}
          <div className="grow">
            <h2>{running ? "Generating unit tests" : finished ? "Generation finished"
              : job.status === "cancelled" ? "Generation cancelled" : "Generation stopped"}</h2>
            <p className="muted">{running ? job.phase : finished ? (job.goals?.met ? "Both goals were met." : job.info || "The goals were not met.")
              : job.error || "No result was produced."}</p>
          </div>
          {running
            ? <button className="btn" onClick={props.onCancel}><Square size={14} /> Cancel</button>
            : <>
                <button className={`btn ${props.onPreview ? "" : "primary"}`} onClick={props.onBack}><ArrowLeft size={15} /> Back to targets</button>
                {props.onPreview && <button className="btn primary" onClick={props.onPreview}>Open preview <ArrowRight size={15} /></button>}
              </>}
        </div>

        <div className="rounds" aria-label="Rounds">
          {Array.from({ length: total }, (_, i) => {
            const h = job.history.find((x) => x.round === i + 1);
            const state = h ? "done" : job.round === i + 1 && running ? "active" : "";
            return (
              <div key={i} className={`round ${state}`}>
                <div className="round-name">{i === 0 ? "First version" : `Repair ${i}`}</div>
                {h ? <div className="round-val">{h.build_ok ? `${h.pass_rate}% pass · ${h.coverage}% cov` : "build errors"}</div>
                  : <div className="round-val muted">{state === "active" ? "working…" : "—"}</div>}
              </div>
            );
          })}
        </div>
        <p className="muted small">
          Goals: {props.goals.pass}% of tests pass and {props.goals.coverage}% line coverage of the target list.
          The preview opens when both are met, or with the current result after {job.max_rounds} repair round{job.max_rounds === 1 ? "" : "s"}.
        </p>

        <div className="log" role="log">
          {props.log.map((l, i) => (
            <div key={i} className={`log-line ${l.level}`}>
              <span className="log-t">{l.t.toFixed(1)}s</span>
              <span>{l.msg}</span>
            </div>
          ))}
          <div ref={end} />
        </div>
      </div>
    </div>
  );
}
