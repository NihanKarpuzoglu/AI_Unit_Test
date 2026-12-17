/*
 * File:    frontend/src/App.tsx
 * Project: AI Unit Test Generator
 * Purpose: Top-level component. Holds the application state (project,
 *          option, commits, target list, goals, model, job) and switches
 *          between the workspace, the progress view and the preview page.
 *          The step headers in the top bar (Project, Target list, Generate,
 *          Preview) jump to every step that has been reached.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { BookOpen, CheckCheck, FolderGit2, FolderOpen, GitBranch, GitCommitHorizontal, Moon, Sun } from "lucide-react";
import { api } from "./api";
import type {
  BuildSettings, Commit, DiffResult, Health, JobState, ProjectInfo, Provider, SymbolNode, Target, TreeNode,
} from "./types";
import { targetKey } from "./types";
import Explorer from "./components/Explorer";
import Viewer from "./components/Viewer";
import TargetList from "./components/TargetList";
import GeneratePanel from "./components/GeneratePanel";
import ProgressView from "./components/ProgressView";
import PreviewPage from "./components/PreviewPage";
import UserGuide from "./components/UserGuide";
import { BuildDialog, ModelDialog } from "./components/Dialogs";
import { Splitter, forgetColumnWidths, useColumns } from "./components/Splitter";
import { Toasts, type Toast } from "./components/ui";

type View = "workspace" | "progress" | "preview";

/** Workspace columns: files, code viewer, target list + generate panel (smallest widths in px). */
const WORKSPACE_MINS = [200, 320, 300];

const store = {
  get: (k: string) => { try { return localStorage.getItem(k) ?? ""; } catch { return ""; } },
  set: (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
};

export default function App() {
  const [dark, setDark] = useState(() => (store.get("aiutg.theme") || (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark");
  const [health, setHealth] = useState<Health | null>(null);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [provider, setProviderId] = useState(store.get("aiutg.provider"));
  const [model, setModel] = useState(store.get("aiutg.model"));

  const [project, setProject] = useState<ProjectInfo | null>(null);
  const [tree, setTree] = useState<TreeNode | null>(null);
  const [diffEnabled, setDiffEnabled] = useState(false);
  const [branches, setBranches] = useState<string[]>([]);
  const [branch, setBranch] = useState("");
  const [commits, setCommits] = useState<Commit[]>([]);
  const [targetCommit, setTargetCommit] = useState("");
  const [baseCommit, setBaseCommit] = useState("");
  const [diff, setDiff] = useState<DiffResult | null>(null);
  const [loading, setLoading] = useState(false);

  const [selected, setSelected] = useState<{ path: string; line?: number; tick: number }>({ path: "", tick: 0 });
  const [targets, setTargets] = useState<Target[]>([]);
  const [symbolCache, setSymbolCache] = useState<Record<string, SymbolNode[]>>({});
  const [passGoal, setPassGoal] = useState("");
  const [coverageGoal, setCoverageGoal] = useState("");
  const [userRequest, setUserRequest] = useState("");
  const [settings, setSettings] = useState<BuildSettings>({
    cxx: "", cc: "", gcov: "", cxx_std: "c++17", include_dirs: "", extra_flags: "", exclude: "", build_scope: "all", test_timeout: 120, max_rounds: 5,
  });

  const [view, setView] = useState<View>("workspace");
  const [job, setJob] = useState<JobState | null>(null);
  const [log, setLog] = useState<JobState["log"]>([]);
  const [starting, setStarting] = useState(false);
  const [dialog, setDialog] = useState<"" | "models" | "build" | "guide">("");
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [flash, setFlash] = useState<{ selector: string; tick: number } | null>(null);
  const logSize = useRef(0);
  const jobStatus = useRef("");
  const viewRef = useRef(view);
  viewRef.current = view;
  const columns = useColumns<HTMLElement>("workspace", WORKSPACE_MINS);

  const mode: "source" | "diff" = project?.has_git && diffEnabled ? "diff" : "source";

  const notify = useCallback((kind: Toast["kind"], text: string) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, kind, text }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), kind === "error" ? 9000 : 4500);
  }, []);

  // ---- start-up --------------------------------------------------------
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    store.set("aiutg.theme", dark ? "dark" : "light");
  }, [dark]);

  const loadModels = useCallback(async () => {
    const { providers: list } = await api.models();
    setProviders(list);
  }, []);

  useEffect(() => {
    api.health().then((h) => {
      setHealth(h);
      setSettings((s) => ({ ...s, cxx: h.defaults.cxx, cc: h.defaults.cc, gcov: h.defaults.gcov, max_rounds: h.defaults.max_rounds }));
    }).catch((e: Error) => notify("error", `The engine did not answer: ${e.message}`));
    loadModels().catch(() => undefined);
    const last = store.get("aiutg.project");
    if (last) openProject(last, true);
    if (!store.get("aiutg.guideSeen")) { setDialog("guide"); store.set("aiutg.guideSeen", "1"); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Pick a sensible connector/model once the list is known.
  useEffect(() => {
    if (!providers.length) return;
    let p = providers.find((x) => x.id === provider);
    if (!p) {
      p = providers.find((x) => x.ready && x.id !== "demo") ?? providers.find((x) => x.id === "open-models") ?? providers[0];
      setProviderId(p.id);
    }
    if (!model && p.models.length) setModel((p.models.find((m) => m.meta?.installed) ?? p.models[0]).id);
  }, [providers, provider, model]);
  useEffect(() => { store.set("aiutg.provider", provider); store.set("aiutg.model", model); }, [provider, model]);

  const setProvider = (id: string) => {
    setProviderId(id);
    const p = providers.find((x) => x.id === id);
    setModel(p?.models.length ? (p.models.find((m) => m.meta?.installed) ?? p.models[0]).id : "");
  };

  // ---- project ---------------------------------------------------------
  const chooseProject = async () => {
    try {
      const path = await api.pickFolder(project?.root ?? "");
      if (path) openProject(path);
    } catch (e) { notify("error", (e as Error).message); }
  };
  const resetSelection = () => { setTargets([]); setSymbolCache({}); setSelected({ path: "", tick: 0 }); };

  async function openProject(path: string, silent = false) {
    try {
      const info = await api.projectInfo(path);
      if (info.root !== project?.root) forgetColumnWidths();   // a new project starts with the default widths
      setProject(info);
      setDiffEnabled(false);
      setDiff(null); setCommits([]); setBranches([]); setBranch(""); setTargetCommit(""); setBaseCommit("");
      resetSelection();
      setTree(null);
      store.set("aiutg.project", info.root);
      setLoading(true);
      setTree(await api.tree(info.root));
    } catch (e) {
      if (!silent) notify("error", (e as Error).message);
      else store.set("aiutg.project", "");
    } finally { setLoading(false); }
  }

  // Difference based option: branches -> commits -> diff.
  useEffect(() => {
    if (mode !== "diff" || !project) return;
    api.branches(project.root).then((b) => { setBranches(b.branches); setBranch((cur) => cur || b.current); })
      .catch((e: Error) => notify("error", e.message));
  }, [mode, project, notify]);

  useEffect(() => {
    if (mode !== "diff" || !project || !branch) return;
    api.commits(project.root, branch).then((c) => {
      setCommits(c.commits);
      setTargetCommit(c.commits[0]?.hash ?? "");
      setBaseCommit("");
    }).catch((e: Error) => notify("error", e.message));
  }, [mode, project, branch, notify]);

  useEffect(() => {
    if (mode !== "diff" || !project || !targetCommit) { setDiff(null); return; }
    let stale = false;
    setLoading(true);
    api.diff(project.root, targetCommit, baseCommit)
      .then((d) => { if (!stale) setDiff(d); })
      .catch((e: Error) => { if (!stale) { setDiff(null); notify("error", e.message); } })
      .finally(() => !stale && setLoading(false));
    return () => { stale = true; };
  }, [mode, project, targetCommit, baseCommit, notify]);

  // The target list belongs to one option and one target commit.
  const firstRun = useRef(true);
  useEffect(() => {
    if (firstRun.current) { firstRun.current = false; return; }
    resetSelection();
  }, [mode, targetCommit]);

  // Keep targets that are still part of the differences when the base moves.
  useEffect(() => {
    if (mode !== "diff" || !diff) return;
    const changed = new Set(diff.files.map((f) => f.path));
    setTargets((ts) => (ts.every((t) => changed.has(t.file)) ? ts : ts.filter((t) => changed.has(t.file))));
  }, [diff, mode]);

  // Symbols of the files in the target list (for the tree view).
  useEffect(() => {
    if (!project) return;
    const commit = mode === "diff" ? targetCommit : "";
    const missing = [...new Set(targets.map((t) => t.file))].filter((f) => !(f in symbolCache));
    missing.forEach((f) => {
      api.symbols(project.root, f, commit).then((r) => setSymbolCache((c) => ({ ...c, [f]: r.symbols }))).catch(() => setSymbolCache((c) => ({ ...c, [f]: [] })));
    });
  }, [targets, project, mode, targetCommit, symbolCache]);

  // ---- target list -----------------------------------------------------
  const targetKeys = useMemo(() => new Set(targets.map(targetKey)), [targets]);
  const addTargets = useCallback((items: Target[]) => {
    setTargets((ts) => { const keys = new Set(ts.map(targetKey)); return [...ts, ...items.filter((t) => !keys.has(targetKey(t)))]; });
  }, []);
  const removeTargets = useCallback((items: Target[]) => {
    const keys = new Set(items.map(targetKey));
    setTargets((ts) => ts.filter((t) => !keys.has(targetKey(t))));
  }, []);
  const select = useCallback((path: string, line?: number) => setSelected({ path, line, tick: Date.now() }), []);

  // ---- generation ------------------------------------------------------
  const prov = providers.find((p) => p.id === provider);
  const running = job?.status === "running";
  const why = running ? "A generation is running - click Generate at the top to follow or cancel it"
    : !project ? "Choose a project folder first"
    : mode === "diff" && !targetCommit ? "Choose a target commit"
    : targets.length === 0 ? "Add at least one item to the target list"
    : !prov ? "Choose an AI model"
    : !prov.ready ? `${prov.label}: ${prov.reason}`
    : !model ? "Choose a model"
    : "";

  const generate = async () => {
    if (!project) return;
    setStarting(true);
    try {
      const started = await api.startJob({
        project_root: project.root, mode, targets, target_commit: mode === "diff" ? targetCommit : "", base_commit: mode === "diff" ? baseCommit : "",
        pass_goal: passGoal === "" ? null : passGoal, coverage_goal: coverageGoal === "" ? null : coverageGoal,
        provider, model, max_rounds: settings.max_rounds, settings, user_request: userRequest.trim(),
      });
      logSize.current = started.log_size;
      jobStatus.current = started.status;
      setLog(started.log);
      setJob(started);
      setView("progress");
    } catch (e) { notify("error", (e as Error).message); }
    finally { setStarting(false); }
  };

  // Poll the job while it is running or re-running.
  const active = !!job && (job.status === "running" || job.busy);
  useEffect(() => {
    if (!job || !active) return;
    const id = job.id;
    const timer = setInterval(async () => {
      try {
        const next = await api.job(id, logSize.current);
        logSize.current = next.log_size;
        if (next.log.length) setLog((l) => [...l, ...next.log]);
        setJob(next);
        // Open the preview only when a generation finishes, not after a
        // re-run, and only if the user is still watching the progress.
        const finished = jobStatus.current === "running" && next.status === "done";
        jobStatus.current = next.status;
        if (finished && viewRef.current === "progress") setView("preview");
        else if (finished) notify("ok", "The tests are ready. Click Preview at the top to open them.");
      } catch { /* try again on the next tick */ }
    }, 600);
    return () => clearInterval(timer);
  }, [job?.id, active, notify]);

  // ---- step headers (Project / Target list / Generate / Preview) ----------
  const step = view === "preview" ? 4 : view === "progress" ? 3 : project ? 2 : 1;
  const hasPreview = !!job?.result && job.status === "done";
  const stepInfo = [
    { label: "Project", reachable: true, go: () => showSection(".projectbar"),
      tip: "Show the project folder and option" },
    { label: "Target list", reachable: !!project, go: () => showSection(".targets"),
      tip: project ? "Show the target list" : "Choose a project folder first" },
    { label: "Generate", reachable: !!job, go: () => setView("progress"),
      tip: job ? "Show the progress and log of the last generation" : "Press Generate test cases first" },
    { label: "Preview", reachable: hasPreview, go: () => setView("preview"),
      tip: hasPreview ? "Open the preview of the generated tests" : "Available when a generation has finished" },
  ];
  /** Go to the workspace and briefly highlight one of its sections. */
  function showSection(selector: string) {
    setView("workspace");
    setFlash({ selector, tick: Date.now() });
  }
  useEffect(() => {
    if (!flash) return;
    const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim() || "#0f766e";
    document.querySelector(flash.selector)?.animate(
      [{ boxShadow: `inset 0 0 0 3px ${accent}` }, { boxShadow: "inset 0 0 0 3px transparent" }],
      { duration: 1100, easing: "ease-out" });
  }, [flash]);

  const targetIndex = commits.findIndex((c) => c.hash === targetCommit);
  const olderCommits = targetIndex >= 0 ? commits.slice(targetIndex + 1) : [];
  const commitLabel = (c: Commit) => `${c.short}  ${c.subject.slice(0, 60)}  (${c.date})`;
  const passNum = passGoal === "" ? health?.defaults.pass_goal ?? 100 : Number(passGoal);
  const covNum = coverageGoal === "" ? health?.defaults.coverage_goal ?? 85 : Number(coverageGoal);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand"><span className="logo"><CheckCheck size={18} strokeWidth={2.6} /></span><span>AI Unit Test Generator</span></div>
        <ol className="steps">
          {stepInfo.map((s, i) => (
            <li key={s.label} className={step === i + 1 ? "current" : s.reachable && (step > i + 1 || i >= 2) ? "done" : ""}>
              <button onClick={s.go} disabled={!s.reachable} title={s.tip} aria-current={step === i + 1 ? "step" : undefined}>
                <span>{i + 1}</span>{s.label}
              </button>
            </li>
          ))}
        </ol>
        <span className="grow" />
        <button className="btn ghost" onClick={() => setDialog("guide")}><BookOpen size={16} /> User guide</button>
        <button className="icon-btn" onClick={() => setDark((d) => !d)} title={dark ? "Switch to light theme" : "Switch to dark theme"} aria-label="Toggle theme">
          {dark ? <Sun size={17} /> : <Moon size={17} />}
        </button>
      </header>

      {view === "workspace" && (
        <>
          <div className="projectbar">
            <button className="btn primary" onClick={chooseProject}><FolderOpen size={16} /> {project ? "Change project" : "Choose project folder"}</button>
            {project ? (
              <div className="project-path" title={project.root}>
                {project.has_git ? <FolderGit2 size={16} className="k-git" /> : <FolderOpen size={16} className="k-dir" />}
                <b>{project.name}</b><span className="muted mono ellipsis">{project.root}</span>
                <span className="badge">{project.source_count} source files</span>
              </div>
            ) : <span className="muted">Choose the folder of your C/C++ project to begin.</span>}
            <span className="grow" />
            <label className={`check mode ${project?.has_git ? "" : "disabled"}`}
              title={project?.has_git ? "Work on the differences between git commits instead of the whole source code" : "Available when the project folder contains a .git folder"}>
              <input type="checkbox" checked={mode === "diff"} disabled={!project?.has_git} onChange={(e) => setDiffEnabled(e.target.checked)} />
              <GitCommitHorizontal size={15} /> Difference based (git commits)
            </label>
          </div>

          {mode === "diff" && (
            <div className="commitbar">
              <label><GitBranch size={14} /> Branch
                <select className="input" value={branch} onChange={(e) => setBranch(e.target.value)}>
                  {branches.map((b) => <option key={b}>{b}</option>)}
                </select>
              </label>
              <label className="grow"><span className="tag target">Target</span> commit
                <select className="input mono grow" value={targetCommit} onChange={(e) => { setTargetCommit(e.target.value); setBaseCommit(""); }}>
                  {commits.map((c) => <option key={c.hash} value={c.hash}>{commitLabel(c)}</option>)}
                </select>
              </label>
              <label className="grow"><span className="tag base">Base</span> commit
                <select className="input mono grow" value={baseCommit} onChange={(e) => setBaseCommit(e.target.value)}>
                  <option value="">Previous commit (default)</option>
                  {olderCommits.map((c) => <option key={c.hash} value={c.hash}>{commitLabel(c)}</option>)}
                </select>
              </label>
              <span className="muted small nowrap">{baseCommit ? `${olderCommits.findIndex((c) => c.hash === baseCommit) + 1} commits compared` : "1 commit compared"}</span>
            </div>
          )}

          <main className="workspace" ref={columns.ref} style={columns.gridStyle("10px")}>
            <Explorer root={project?.root ?? ""} mode={mode} tree={tree} diff={diff} baseCommit={baseCommit} selected={selected.path}
              onSelect={select} targetKeys={targetKeys} onAdd={addTargets} onRemove={removeTargets} loading={loading} />
            <Splitter {...columns.splitter(0)} />
            <Viewer root={project?.root ?? ""} mode={mode} path={selected.path} line={selected.line} lineTick={selected.tick} diff={diff} baseCommit={baseCommit}
              dark={dark} targetKeys={targetKeys} onAdd={addTargets} onRemove={removeTargets} onJump={(line) => select(selected.path, line)} />
            <Splitter {...columns.splitter(1)} />
            <div className="side">
              <TargetList targets={targets} symbols={symbolCache} onRemove={removeTargets} onClear={() => setTargets([])} onOpen={select} />
              <GeneratePanel passGoal={passGoal} coverageGoal={coverageGoal} setPassGoal={setPassGoal} setCoverageGoal={setCoverageGoal}
                userRequest={userRequest} setUserRequest={setUserRequest}
                defaults={health?.defaults ?? { pass_goal: 100, coverage_goal: 85 }} providers={providers} provider={provider} model={model}
                setProvider={setProvider} setModel={setModel} openModels={() => setDialog("models")} openBuild={() => setDialog("build")}
                canGenerate={!why} why={why} onGenerate={generate} starting={starting} />
            </div>
          </main>
        </>
      )}

      {view === "progress" && job && (
        <ProgressView job={job} log={log} goals={{ pass: passNum, coverage: covNum }}
          onCancel={() => api.cancelJob(job.id).catch(() => undefined)} onBack={() => setView("workspace")}
          onPreview={hasPreview ? () => setView("preview") : undefined} />
      )}

      {view === "preview" && job && job.result && (
        <PreviewPage key={job.id} job={job} log={log} dark={dark} onBack={() => setView("workspace")} notify={notify}
          resultsDb={health?.results_db ?? ""} onRecorded={(id) => setJob((j) => (j ? { ...j, recorded_id: id } : j))}
          onRerunStarted={(j) => { logSize.current = j.log_size; jobStatus.current = j.status; setLog(j.log); setJob(j); }} />
      )}

      {dialog === "models" && <ModelDialog providers={providers} reload={loadModels} notify={notify} onClose={() => setDialog("")} />}
      {dialog === "build" && <BuildDialog settings={settings} health={health} onSave={setSettings} onClose={() => setDialog("")} />}
      {dialog === "guide" && <UserGuide onClose={() => setDialog("")} />}
      <Toasts toasts={toasts} dismiss={(id) => setToasts((t) => t.filter((x) => x.id !== id))} />
    </div>
  );
}
