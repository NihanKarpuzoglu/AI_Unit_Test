/*
 * File:    frontend/src/types.ts
 * Project: AI Unit Test Generator
 * Purpose: TypeScript shapes of the data exchanged with the backend API.
 */

export interface ProjectInfo {
  root: string;
  name: string;
  has_git: boolean;
  default_test_dir: string;
  file_count: number;
  source_count: number;
}

export interface TreeNode {
  name: string;
  path: string;
  type: "dir" | "file";
  source?: boolean;
  test?: boolean;             // a test file of the project (left out of "Select all source files")
  children?: TreeNode[];
}

export interface SymbolNode {
  kind: "namespace" | "class" | "function";
  name: string;
  qualified_name: string;
  display: string;
  start_line: number;
  end_line: number;
  signature: string;
  is_definition: boolean;
  access: string;
  children: SymbolNode[];
  file?: string;
}

/** One entry of the target list for unit tests. */
export interface Target {
  kind: "file" | "class" | "function";
  file: string;
  name: string;
  start_line: number;
  end_line: number;
}

export interface Commit {
  hash: string;
  short: string;
  author: string;
  date: string;
  subject: string;
  parents: string[];
}

export interface DiffFile {
  status: string;
  path: string;
  old_path: string;
  additions: number;
  deletions: number;
  source: boolean;
  test: boolean;              // a test file (left out of "Add all differences")
  symbols: SymbolNode[];
}

export interface DiffResult {
  base: string;
  target: string;
  base_is_default: boolean;
  base_is_empty: boolean;
  files: DiffFile[];
}

export interface DiffRow {
  t: "eq" | "chg" | "add" | "del";
  ln: number | null;
  l: string;
  rn: number | null;
  r: string;
}

export interface ModelMeta {
  maker?: string;
  released?: string;
  runs?: "local" | "cloud";
  size?: string;
  license?: string;
  note?: string;
  installed?: boolean;
  pull?: { status: string; detail: string; percent: number } | null;
}

export interface ModelEntry {
  id: string;
  label: string;
  meta?: ModelMeta;
}

export interface Provider {
  id: string;
  label: string;
  description: string;
  needs_api_key: boolean;
  has_api_key: boolean;
  /** "saved" = entered in the GUI and kept on this computer, "env" = environment variable. */
  key_source: "saved" | "env" | "";
  /** Last characters of the key, e.g. "…a1B2" (never the whole key). */
  key_hint: string;
  api_key_env: string;
  /** Set-up guide shown in the AI models dialog (empty for connectors without one). */
  setup: { intro?: string; steps?: string[]; links?: { label: string; url: string }[]; notes?: string[] };
  base_url: string;
  base_url_editable: boolean;
  ready: boolean;
  reason: string;
  allow_custom_model: boolean;
  models: ModelEntry[];
}

export interface BuildSettings {
  cxx: string;
  cc: string;
  gcov: string;
  cxx_std: string;
  include_dirs: string;
  extra_flags: string;
  exclude: string;
  build_scope: "all" | "targets";
  test_timeout: number;
  max_rounds: number;
}

export interface TestCase {
  /** GoogleTest filter name ("Suite.Name"). */
  id?: string;
  suite: string;
  name: string;
  status: "passed" | "failed";
  time: number;
  file: string;
  line: number;
  message: string;
  /** Target lines this test covers when run alone: {file: [line numbers]}.
   *  null when it was not measured (limits reached), missing on old results. */
  covers?: Record<string, number[]> | null;
}

/** Coverage of one target file. ``lines`` maps executable target lines to hit counts. */
export interface CoverageFile {
  file: string;
  covered: number;
  total: number;
  percent: number;
  lines: Record<string, number>;
  source?: string;
}

export interface CoverageTarget extends Target {
  label: string;
  covered: number;
  total: number;
  percent: number;
  uncovered: { file: string; lines: number[] }[];
}

export interface RunResult {
  build: { ok: boolean; stage: string; file_errors: Record<string, string>; link_error: string; warnings: string[] };
  tests: { total: number; passed: number; failed: number; pass_rate: number; cases: TestCase[]; crashed: boolean; output: string };
  coverage: {
    covered: number; total: number; percent: number; targets: CoverageTarget[];
    files: CoverageFile[];
    per_test_complete?: boolean;
  };
  duration: number;
}

export interface Goals {
  pass_goal: number;
  coverage_goal: number;
  pass_met: boolean;
  coverage_met: boolean;
  met: boolean;
}

export interface HistoryEntry {
  round: number;
  label: string;
  build_ok: boolean;
  tests: number;
  passed: number;
  pass_rate: number;
  coverage: number;
  /** Seconds the model took to write or repair the tests (0 for a manual run). */
  model_seconds?: number;
  /** Seconds to build, run and measure the tests. */
  run_seconds?: number;
}

/** Reply of "Save result to database". */
export interface RecordResult {
  saved: boolean;
  id: number;
  /** True when this run was saved before and its row was replaced. */
  updated: boolean;
  path: string;
}

export interface JobState {
  id: string;
  status: "running" | "done" | "error" | "cancelled";
  busy: boolean;
  phase: string;
  round: number;
  max_rounds: number;
  log: { t: number; level: string; msg: string }[];
  log_size: number;
  history: HistoryEntry[];
  error: string;
  mode: "source" | "diff";
  project_root: string;
  default_output_dir: string;
  provider: string;
  model: string;
  /** The user's additional request to the model ("" when none). */
  user_request: string;
  /** Row number in the results database once the result was saved there. */
  recorded_id: number | null;
  files?: Record<string, string>;
  result?: RunResult;
  goals?: Goals;
  goals_met?: boolean;
  info?: string;
}

export interface Health {
  version: string;
  toolchain: Record<string, string | null>;
  defaults: { pass_goal: number; coverage_goal: number; max_rounds: number; cxx: string; cc: string; gcov: string; test_subdir: string };
  /** File of the results database. */
  results_db: string;
}

export const targetKey = (t: Target) => `${t.kind}|${t.file}|${t.name}|${t.kind === "file" ? 0 : t.start_line}`;

export const symbolToTarget = (s: SymbolNode, file: string): Target => ({
  kind: s.kind === "class" ? "class" : "function",
  file,
  name: s.qualified_name,
  start_line: s.start_line,
  end_line: s.end_line,
});

export const fileTarget = (file: string): Target => ({ kind: "file", file, name: "", start_line: 0, end_line: 0 });
