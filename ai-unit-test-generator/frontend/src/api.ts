/*
 * File:    frontend/src/api.ts
 * Project: AI Unit Test Generator
 * Purpose: Small typed client for the backend JSON API (/api/...). The GUI
 *          runs in the desktop window (run.py); every call goes through the
 *          window's JavaScript bridge to the Python engine in the same
 *          process, not over the network.
 */
import type {
  Commit, DiffResult, DiffRow, Health, JobState, ProjectInfo, Provider, RecordResult, SymbolNode, TreeNode,
} from "./types";

interface Bridge {
  request(method: string, url: string, body: string | null): Promise<{ status: number; body: string }>;
  pick_folder(initial: string): Promise<string | null>;
}

declare global {
  interface Window { pywebview?: { api: Bridge } }
}

/** Resolves once pywebview has injected ``window.pywebview.api``. */
const bridge: Promise<Bridge> = new Promise((resolve) => {
  const ready = () => window.pywebview?.api?.request && resolve(window.pywebview.api);
  if (!ready()) window.addEventListener("pywebviewready", () => { ready(); }, { once: true });
});

async function request<T>(url: string, init?: { method?: string; body?: string }): Promise<T> {
  const res = await (await bridge).request(init?.method ?? "GET", url, init?.body ?? null);
  let data: unknown = null;
  try { data = JSON.parse(res.body); } catch { /* not JSON */ }
  if (res.status < 200 || res.status >= 300) {
    const detail = (data as { detail?: unknown } | null)?.detail;
    throw new Error(detail === undefined ? `Error ${res.status}` : typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data as T;
}

const qs = (params: Record<string, string | number | boolean | undefined>) =>
  Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== "")
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`)
    .join("&");

const post = <T,>(url: string, body: unknown) => request<T>(url, { method: "POST", body: JSON.stringify(body) });

export interface FileData {
  path: string;
  content: string | null;
  binary: boolean;
  source: boolean;
  symbols: SymbolNode[];
}

export interface SearchResult {
  files: { path: string; name: string }[];
  symbols: SymbolNode[];
}

export const api = {
  health: () => request<Health>("/api/health"),
  /** Native "Select folder" dialog; null when cancelled. */
  pickFolder: async (initial = "") => (await bridge).pick_folder(initial),
  projectInfo: (root: string) => request<ProjectInfo>(`/api/project/info?${qs({ root })}`),
  tree: (root: string) => request<TreeNode>(`/api/project/tree?${qs({ root })}`),
  file: (root: string, path: string, commit = "") => request<FileData>(`/api/project/file?${qs({ root, path, commit })}`),
  symbols: (root: string, path: string, commit = "") =>
    request<{ symbols: SymbolNode[] }>(`/api/project/symbols?${qs({ root, path, commit })}`),
  search: (root: string, q: string, commit = "", base = "") =>
    request<SearchResult>(`/api/project/search?${qs({ root, q, commit, base })}`),
  branches: (root: string) => request<{ branches: string[]; current: string }>(`/api/git/branches?${qs({ root })}`),
  commits: (root: string, branch: string) => request<{ commits: Commit[] }>(`/api/git/commits?${qs({ root, branch })}`),
  diff: (root: string, target: string, base = "") => request<DiffResult>(`/api/git/diff?${qs({ root, target, base })}`),
  fileDiff: (root: string, target: string, base: string, path: string, old_path: string) =>
    request<{ rows: DiffRow[]; old_exists: boolean; new_exists: boolean }>(
      `/api/git/filediff?${qs({ root, target, base, path, old_path })}`),
  models: () => request<{ providers: Provider[] }>("/api/models"),
  configureModel: (provider: string, api_key: string | null, base_url: string | null) =>
    post<Provider>("/api/models/configure", { provider, api_key, base_url }),
  disconnectModel: (provider: string) => post<Provider>("/api/models/disconnect", { provider }),
  pullModel: (model: string) => post<{ status: string }>("/api/models/pull", { model }),
  startJob: (body: unknown) => post<JobState>("/api/jobs", body),
  job: (id: string, since = 0) => request<JobState>(`/api/jobs/${id}?since=${since}`),
  cancelJob: (id: string) => post<{ ok: boolean }>(`/api/jobs/${id}/cancel`, {}),
  rerun: (id: string, files: Record<string, string>) => post<JobState>(`/api/jobs/${id}/rerun`, { files }),
  confirm: (id: string, files: Record<string, string>, output_dir: string, overwrite: boolean) =>
    post<{ saved: boolean; conflicts?: string[]; output_dir: string; files?: string[] }>(
      `/api/jobs/${id}/confirm`, { files, output_dir, overwrite }),
  /** Save the run's result to the results database (again = update). */
  recordResult: (id: string, note: string) => post<RecordResult>(`/api/jobs/${id}/record`, { note }),
};
