/*
 * File:    frontend/src/components/PreviewPage.tsx
 * Project: AI Unit Test Generator
 * Purpose: The preview page. Shows the generated test cases in an editor,
 *          the target code with per-line coverage (clicking a test case
 *          highlights the lines it covers), the pass/fail and coverage
 *          results, the "Run & take coverage" button for re-running edited
 *          tests, the output folder chooser, the "Confirm" button that
 *          saves the tests and "Save result to database", which stores the
 *          run in the results database. The three sections target code |
 *          test code | test cases stand side by side: the borders between
 *          them can be dragged and each can be collapsed into a narrow strip
 *          (one always stays open). The summary cards can be hidden too.
 */
import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle, ArrowLeft, CheckCircle2, ChevronDown, ChevronRight, ChevronUp, CircleAlert, Database, FlaskConical, FolderOpen, Info, Loader2, Play,
  RotateCcw, Save, XCircle,
} from "lucide-react";
import { api } from "../api";
import type { JobState, TestCase } from "../types";
import CoverageView, { firstCovered, ranges, type CoverageJump } from "./CoverageView";
import { CollapseButton, CollapsedStrip, Splitter, useColumns, useLayoutState } from "./Splitter";
import { Code, KindIcon, Meter, Modal } from "./ui";

type Tab = "tests" | "coverage" | "build" | "history";

/** Columns of the preview: target code | test code | test cases and results.
 *  Smallest widths (px) and default flex factors: keep them in step with
 *  .preview-main in styles.css. */
const COLUMN_MINS = [260, 260, 300];
const COLUMN_DEFAULTS = [1, 1.2, 0.9];
const TARGET = 0, EDITOR = 1, RESULTS = 2;

/** 75 -> "1 min 15 s", 8.24 -> "8.2 s". */
const duration = (seconds: number) => {
  if (seconds < 60) return `${seconds.toFixed(seconds < 10 ? 1 : 0)} s`;
  const s = Math.round(seconds);
  return `${Math.floor(s / 60)} min ${s % 60} s`;
};

export default function PreviewPage(props: {
  job: JobState; log: JobState["log"]; dark: boolean; onBack: () => void; onRerunStarted: (job: JobState) => void;
  notify: (kind: "ok" | "error" | "info", text: string) => void;
  /** File of the results database, shown in the save dialog. */
  resultsDb: string;
  /** The result was saved to the results database as this row. */
  onRecorded: (id: number) => void;
}) {
  const { job } = props;
  const result = job.result!;
  const goals = job.goals!;
  const [files, setFiles] = useState<Record<string, string>>(job.files ?? {});
  const [active, setActive] = useState(Object.keys(job.files ?? {})[0] ?? "");
  const [tab, setTab] = useState<Tab>(result.build.ok ? "tests" : "build");
  const [outDir, setOutDir] = useState(job.default_output_dir);
  const [conflicts, setConflicts] = useState<string[] | null>(null);
  const [saved, setSaved] = useState<{ dir: string; files: string[] } | null>(null);
  const [openCase, setOpenCase] = useState<Set<string>>(new Set());
  // Last "show this test" jump: only the test file it belongs to scrolls there.
  const [line, setLine] = useState<{ file: string; n: number; tick: number }>({ file: "", n: 0, tick: 0 });
  const [onlyFailed, setOnlyFailed] = useState(false);
  const [selectedCase, setSelectedCase] = useState<string | null>(null);
  const [covJump, setCovJump] = useState<CoverageJump | null>(null);
  // "Save result to database": the dialog, its note and the saving state.
  const [recordOpen, setRecordOpen] = useState(false);
  const [note, setNote] = useState("");
  const [recording, setRecording] = useState(false);
  // Column widths and collapsed columns, and whether the summary cards are
  // shown: kept for this session like the other pages' columns.
  const cols = useColumns("preview-columns", COLUMN_MINS, undefined, COLUMN_DEFAULTS);
  const [summaryOpen, setSummaryOpen] = useLayoutState("preview:summary", true);
  const folded = (i: number) => (cols.collapsed[i] ? "folded" : "");
  const collapse = (i: number, label: string) => (
    <CollapseButton label={label} onClick={() => cols.setCollapsed(i, true)} disabled={!cols.canCollapse(i)} />
  );

  // Take over the files of a finished run (the engine stores what was run).
  useEffect(() => { if (!job.busy && job.files) setFiles(job.files); }, [job.busy, job.history.length]);
  useEffect(() => { setSelectedCase(null); }, [job.history.length]);
  useEffect(() => { if (!job.busy && !result.build.ok) setTab("build"); }, [job.busy, job.history.length]);

  const dirty = useMemo(() => JSON.stringify(files) !== JSON.stringify(job.files ?? {}), [files, job.files]);
  const failedCount = result.tests.failed;
  const buildProblems = Object.keys(result.build.file_errors).length + (result.build.link_error ? 1 : 0) + result.build.warnings.length;

  const run = async () => {
    try { props.onRerunStarted(await api.rerun(job.id, files)); setSaved(null); }
    catch (e) { props.notify("error", (e as Error).message); }
  };
  const confirm = async (overwrite: boolean) => {
    try {
      const r = await api.confirm(job.id, files, outDir, overwrite);
      if (!r.saved) { setConflicts(r.conflicts ?? []); return; }
      setConflicts(null);
      setSaved({ dir: r.output_dir, files: r.files ?? [] });
      props.notify("ok", `Saved ${r.files?.length ?? 0} files to ${r.output_dir}`);
    } catch (e) { props.notify("error", (e as Error).message); }
  };
  const record = async () => {
    setRecording(true);
    try {
      const r = await api.recordResult(job.id, note);
      props.onRecorded(r.id);
      setRecordOpen(false);
      props.notify("ok", `${r.updated ? "Updated" : "Saved"} run #${r.id} in the results database`);
    } catch (e) { props.notify("error", (e as Error).message); }
    finally { setRecording(false); }
  };
  // Rounds in which the model wrote or repaired tests (manual runs excluded).
  const modelRounds = job.history.filter((h) => h.label !== "manual run");
  const browse = async () => {
    try {
      const path = await api.pickFolder(outDir || job.project_root);
      if (path) setOutDir(path);
    } catch (e) { props.notify("error", (e as Error).message); }
  };
  const jumpToTest = (file: string, n: number) => {
    if (files[file] !== undefined) { setActive(file); setLine({ file, n, tick: Date.now() }); }
  };

  const caseKey = (c: TestCase) => `${c.suite}.${c.name}`;
  const selected = result.tests.cases.find((c) => caseKey(c) === selectedCase) ?? null;
  /** Select a test (or unselect it): show it in the test editor and hop to
   *  the first target line it covers. */
  const selectCase = (c: TestCase) => {
    const k = caseKey(c);
    if (k === selectedCase) { setSelectedCase(null); return; }
    setSelectedCase(k);
    jumpToTest(c.file, c.line);
    const at = firstCovered(c, result.coverage.files);
    if (at) setCovJump({ ...at, tick: Date.now() });
  };
  const toggleMessage = (k: string) => setOpenCase((s) => { const n = new Set(s); n.has(k) ? n.delete(k) : n.add(k); return n; });

  const cases = result.tests.cases.filter((c) => !onlyFailed || c.status === "failed");

  return (
    <div className="preview">
      <div className={`banner ${goals.met ? "ok" : "info"}`}>
        {goals.met ? <CheckCircle2 size={20} /> : <Info size={20} />}
        <div className="grow">
          <b>{goals.met ? "Goals met" : "Goals not met"}</b>{" "}
          {goals.met
            ? `- ${result.tests.passed} of ${result.tests.total} tests pass and ${result.coverage.percent}% of the target lines are covered.`
            : <span>- {job.info}</span>}
        </div>
        {!summaryOpen && (
          <span className="banner-stats nowrap">
            Pass rate <b>{result.tests.pass_rate}%</b> · Coverage <b>{result.coverage.percent}%</b> · Build <b>{result.build.ok ? "OK" : "failed"}</b>
          </span>
        )}
        <span className="muted nowrap">{job.provider} / {job.model}</span>
        <button className="link-btn nowrap summary-toggle" onClick={() => setSummaryOpen(!summaryOpen)} aria-expanded={summaryOpen}
          title={summaryOpen ? "Hide the pass rate, coverage and build cards to make the sections taller" : "Show the pass rate, coverage and build cards"}>
          {summaryOpen ? <><ChevronUp size={14} /> Hide summary</> : <><ChevronDown size={14} /> Show summary</>}
        </button>
      </div>

      {summaryOpen && <div className="stats">
        <div className="stat">
          <div className="stat-top"><span>Pass rate</span>{goals.pass_met ? <CheckCircle2 size={16} className="ok-ic" /> : <CircleAlert size={16} className="warn-ic" />}</div>
          <div className="stat-val">{result.tests.pass_rate}<small>%</small></div>
          <Meter value={result.tests.pass_rate} goal={goals.pass_goal} met={goals.pass_met} />
          <div className="muted small">{result.tests.passed} passed · {result.tests.failed} failed · goal {goals.pass_goal}%</div>
        </div>
        <div className="stat">
          <div className="stat-top"><span>Coverage of targets</span>{goals.coverage_met ? <CheckCircle2 size={16} className="ok-ic" /> : <CircleAlert size={16} className="warn-ic" />}</div>
          <div className="stat-val">{result.coverage.percent}<small>%</small></div>
          <Meter value={result.coverage.percent} goal={goals.coverage_goal} met={goals.coverage_met} />
          <div className="muted small">{result.coverage.covered} of {result.coverage.total} lines (gcov) · goal {goals.coverage_goal}%</div>
        </div>
        <div className="stat">
          <div className="stat-top"><span>Build</span>{result.build.ok ? <CheckCircle2 size={16} className="ok-ic" /> : <XCircle size={16} className="bad-ic" />}</div>
          <div className="stat-val sm">{result.build.ok ? "OK" : result.build.stage === "link" ? "Link error" : "Compile error"}</div>
          <div className="muted small">{Object.keys(files).length} test file{Object.keys(files).length === 1 ? "" : "s"} · {result.tests.total} tests · {result.duration}s</div>
          <div className="muted small">Run {job.history.length} of this session</div>
        </div>
      </div>}

      <div className="preview-main" ref={cols.ref} style={cols.gridStyle("10px")}>
        {cols.collapsed[TARGET] && (
          <CollapsedStrip label="Target code" detail={`${result.coverage.percent}% covered`} onExpand={() => cols.setCollapsed(TARGET, false)} />
        )}
        <CoverageView files={result.coverage.files} selected={selected} jump={covJump} dark={props.dark} className={folded(TARGET)}
          perTestComplete={result.coverage.per_test_complete !== false} onClear={() => setSelectedCase(null)} actions={collapse(TARGET, "target code")} />
        <Splitter {...cols.splitter(0)} />

        {cols.collapsed[EDITOR] && <CollapsedStrip label="Test code" detail={dirty ? "edited" : undefined} onExpand={() => cols.setCollapsed(EDITOR, false)} />}
        <section className={`panel editor ${folded(EDITOR)}`}>
          <header className="panel-head tabs-head">
            <span className="panel-title"><FlaskConical size={14} /> Test code</span>
            {Object.keys(files).map((name) => (
              <button key={name} className={`tab ${active === name ? "active" : ""}`} onClick={() => setActive(name)}>
                {name}{result.build.file_errors[name] ? <XCircle size={13} className="bad-ic" /> : null}
                {files[name] !== (job.files ?? {})[name] && <span className="dot edit" title="Edited since the last run" />}
              </button>
            ))}
            <span className="grow" />
            {dirty && (
              <button className="link-btn" onClick={() => setFiles(job.files ?? {})} title="Discard edits made since the last run"><RotateCcw size={13} /> Revert edits</button>
            )}
            {collapse(EDITOR, "test code")}
          </header>
          <div className="editor-body">
            {active && <Code key={active} value={files[active] ?? ""} dark={props.dark} editable onChange={(v) => setFiles((f) => ({ ...f, [active]: v }))}
              line={line.file === active ? line.n : 0} lineTick={line.tick} />}
          </div>
          <div className="editor-foot muted small">You can edit the tests here. Press "Run &amp; take coverage" to build and measure your edits.</div>
        </section>
        <Splitter {...cols.splitter(1)} />

        {cols.collapsed[RESULTS] && (
          <CollapsedStrip label="Test cases" detail={`${result.tests.passed} of ${result.tests.total} pass`} onExpand={() => cols.setCollapsed(RESULTS, false)} />
        )}
        <section className={`panel results ${folded(RESULTS)}`}>
          <header className="panel-head tabs-head">
            <button className={`tab ${tab === "tests" ? "active" : ""}`} onClick={() => setTab("tests")}>Tests <span className="count">{result.tests.total}</span></button>
            <button className={`tab ${tab === "coverage" ? "active" : ""}`} onClick={() => setTab("coverage")}>Coverage</button>
            <button className={`tab ${tab === "build" ? "active" : ""}`} onClick={() => setTab("build")}>Build {buildProblems > 0 && <span className="count bad">{buildProblems}</span>}</button>
            <button className={`tab ${tab === "history" ? "active" : ""}`} onClick={() => setTab("history")}>History</button>
            <span className="grow" />
            {collapse(RESULTS, "the test cases")}
          </header>
          <div className="panel-scroll">
            {job.busy && <div className="overlay"><Loader2 size={22} className="spin accent" /> {job.phase}…</div>}
            {tab === "tests" && (
              <>
                {failedCount > 0 && (
                  <label className="check pad"><input type="checkbox" checked={onlyFailed} onChange={(e) => setOnlyFailed(e.target.checked)} /> Show only the {failedCount} failed</label>
                )}
                {result.tests.total === 0 && <div className="empty">No test ran. See the Build tab.</div>}
                {result.tests.total > 0 && (
                  <div className="muted small pad">Click a test to highlight the target lines it covers.</div>
                )}
                {cases.map((c) => {
                  const k = caseKey(c);
                  const open = openCase.has(k);
                  const covered = c.covers ? Object.values(c.covers).reduce((s, l) => s + l.length, 0) : null;
                  return (
                    <div key={k} className="case">
                      <div className={`row ${selectedCase === k ? "selected" : ""}`} onClick={() => selectCase(c)}
                        title={covered === null ? undefined : `Covers ${covered} target line${covered === 1 ? "" : "s"}`}>
                        <span className="chev">{c.message
                          ? <button className="chev-btn" onClick={(e) => { e.stopPropagation(); toggleMessage(k); }} title={open ? "Hide the failure message" : "Show the failure message"}>
                              {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                            </button>
                          : null}</span>
                        {c.status === "passed" ? <CheckCircle2 size={14} className="ok-ic" /> : <XCircle size={14} className="bad-ic" />}
                        <span className="grow ellipsis mono-sm" title={k}><span className="muted">{c.suite}.</span>{c.name}</span>
                        <button className="link-btn" onClick={(e) => { e.stopPropagation(); jumpToTest(c.file, c.line); }} title="Show in the editor">{c.file}:{c.line}</button>
                      </div>
                      {open && c.message && <pre className="case-msg">{c.message}</pre>}
                    </div>
                  );
                })}
              </>
            )}
            {tab === "coverage" && (
              <div className="cov-list">
                {result.coverage.total === 0 && <div className="notice warn">No executable target lines were measured. Check the Build tab.</div>}
                {result.coverage.targets.map((t) => (
                  <div key={`${t.kind}|${t.file}|${t.label}`} className="cov-item">
                    <div className="cov-top">
                      <KindIcon kind={t.kind} />
                      <span className="grow ellipsis mono-sm" title={`${t.label} (${t.file})`}>{t.label}</span>
                      <b>{t.total ? `${t.percent}%` : "n/a"}</b>
                    </div>
                    <Meter value={t.percent} goal={goals.coverage_goal} met={t.total ? t.percent >= goals.coverage_goal : undefined} />
                    <div className="muted small">{t.covered} of {t.total} lines covered{t.kind !== "file" ? ` · ${t.file}` : ""}</div>
                    {t.uncovered.map((u) => (
                      <div key={u.file} className="uncovered"><span className="muted">Not covered in {u.file}:</span> {ranges(u.lines)}</div>
                    ))}
                  </div>
                ))}
              </div>
            )}
            {tab === "build" && (
              <div className="build-list">
                {buildProblems === 0 && <div className="empty">The build finished without problems.</div>}
                {Object.entries(result.build.file_errors).map(([name, text]) => (
                  <div key={name}><div className="group-label bad"><XCircle size={13} /> Compile error in {name}</div><pre className="case-msg">{text}</pre></div>
                ))}
                {result.build.link_error && <div><div className="group-label bad"><XCircle size={13} /> Link error</div><pre className="case-msg">{result.build.link_error}</pre></div>}
                {result.build.warnings.map((w, i) => (
                  <div key={i}><div className="group-label warn"><AlertTriangle size={13} /> Project build warning</div><pre className="case-msg">{w}</pre></div>
                ))}
                <div className="group-label">Activity log</div>
                <pre className="case-msg plain">{props.log.map((l) => `${l.t.toFixed(1).padStart(6)}s  ${l.msg}`).join("\n")}</pre>
              </div>
            )}
            {tab === "history" && (
              <table className="table">
                <thead><tr><th>#</th><th>Step</th><th>Tests</th><th>Pass rate</th><th>Coverage</th><th>Time</th></tr></thead>
                <tbody>
                  {job.history.map((h, i) => (
                    <tr key={i}><td>{i + 1}</td><td>{h.label}</td><td>{h.build_ok ? `${h.passed}/${h.tests}` : "build error"}</td><td>{h.pass_rate}%</td><td>{h.coverage}%</td>
                      <td className="nowrap" title={h.run_seconds === undefined ? undefined : `Model ${duration(h.model_seconds ?? 0)}, build and run ${duration(h.run_seconds)}`}>
                        {h.run_seconds === undefined ? "" : duration((h.model_seconds ?? 0) + h.run_seconds)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </section>
      </div>

      <div className="action-bar">
        <button className="btn" onClick={props.onBack}><ArrowLeft size={15} /> Back to targets</button>
        <button className="btn" onClick={() => setRecordOpen(true)} disabled={job.busy}
          title={job.recorded_id
            ? `Saved in the results database as run #${job.recorded_id}. Click to save it again (updates that row).`
            : "Store this run's result in the results database to compare runs later"}>
          {job.recorded_id ? <CheckCircle2 size={15} className="ok-ic" /> : <Database size={15} />}
          {job.recorded_id ? ` Saved as run #${job.recorded_id}` : " Save result to database"}
        </button>
        <label className="out-dir grow">
          <span>Save tests to</span>
          <input className="input mono grow" value={outDir} onChange={(e) => setOutDir(e.target.value)} spellCheck={false} />
          <button className="btn" onClick={browse}><FolderOpen size={15} /> Browse</button>
        </label>
        <button className="btn" onClick={run} disabled={job.busy} title="Build and run the tests as shown in the editor, then take coverage with gcov">
          {job.busy ? <Loader2 size={15} className="spin" /> : <Play size={15} />} Run &amp; take coverage{dirty ? " *" : ""}
        </button>
        <button className="btn primary" onClick={() => confirm(false)} disabled={job.busy} title="Save the tests, including your edits, to the folder on the left">
          <Save size={15} /> Confirm
        </button>
      </div>
      {saved && (
        <div className="saved-note"><CheckCircle2 size={15} className="ok-ic" /> Saved to <code>{saved.dir}</code>: {saved.files.join(", ")}{dirty ? " (includes edits that were not run yet)" : ""}</div>
      )}

      {conflicts && (
        <Modal title="Replace existing files?" onClose={() => setConflicts(null)}
          footer={<><button className="btn" onClick={() => setConflicts(null)}>Cancel</button><button className="btn danger" onClick={() => confirm(true)}>Replace files</button></>}>
          <p>These files already exist in <code>{outDir}</code> and will be replaced:</p>
          <ul className="plain-list">{conflicts.map((c) => <li key={c}><code>{c}</code></li>)}</ul>
        </Modal>
      )}

      {recordOpen && (
        <Modal title={job.recorded_id ? `Update run #${job.recorded_id} in the results database` : "Save result to the results database"}
          icon={<Database size={17} />} onClose={() => setRecordOpen(false)}
          footer={<>
            <button className="btn" onClick={() => setRecordOpen(false)}>Cancel</button>
            <button className="btn primary" onClick={record} disabled={recording}>
              {recording ? <Loader2 size={15} className="spin" /> : <Database size={15} />} {job.recorded_id ? "Update" : "Save"}
            </button>
          </>}>
          <p>The result shown on this page is stored together with the project and target size, the model,
            the time of each round, the pass and fail counts, the coverage and the names of the failed tests.</p>
          <dl className="kv">
            <dt>Project</dt><dd className="ellipsis" title={job.project_root}>{job.project_root}</dd>
            <dt>Model</dt><dd>{job.provider} / {job.model}</dd>
            <dt>Rounds</dt><dd>{modelRounds.length}{job.history.length > modelRounds.length ? `, then ${job.history.length - modelRounds.length} run(s) of your edits` : ""}</dd>
            <dt>Result</dt><dd>{result.tests.passed} of {result.tests.total} tests pass, {result.coverage.percent}% line coverage</dd>
            <dt>Additional request</dt><dd>{job.user_request ? <span className="pre-line">{job.user_request}</span> : "no"}</dd>
          </dl>
          {dirty && <div className="notice warn small">The editor has changes that were not run. They are not part of this result: press "Run &amp; take coverage" first to include them.</div>}
          <label className="request-box">
            <span>Note <span className="muted">(optional, for example how useful the tests are)</span></span>
            <textarea className="input" rows={3} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} aria-label="Note" />
          </label>
          {props.resultsDb && <div className="muted small db-path">Database file: <code>{props.resultsDb}</code></div>}
        </Modal>
      )}
    </div>
  );
}
