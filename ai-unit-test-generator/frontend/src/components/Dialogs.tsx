/*
 * File:    frontend/src/components/Dialogs.tsx
 * Project: AI Unit Test Generator
 * Purpose: The "AI models" dialog (catalog of the shipped open-source
 *          models with download, API keys and endpoints of the other
 *          connectors) and the "Build settings" dialog (compiler, flags,
 *          repair rounds).
 */
import { useEffect, useState } from "react";
import { Bot, CheckCircle2, Cloud, Download, ExternalLink, HardDrive, Loader2, Settings2, Unplug, Wrench } from "lucide-react";
import { api } from "../api";
import type { BuildSettings, Health, Provider } from "../types";
import { Modal } from "./ui";

export function ModelDialog(props: { providers: Provider[]; reload: () => Promise<void>; onClose: () => void; notify: (kind: "ok" | "error", text: string) => void }) {
  const [tab, setTab] = useState(props.providers[0]?.id ?? "");
  const [key, setKey] = useState("");
  const [url, setUrl] = useState("");
  const provider = props.providers.find((p) => p.id === tab);
  const pulling = provider?.models.some((m) => m.meta?.pull?.status === "running");

  useEffect(() => { setKey(""); setUrl(provider?.base_url ?? ""); }, [tab, provider?.base_url]);
  useEffect(() => {
    if (!pulling) return;
    const timer = setInterval(() => props.reload(), 1500);
    return () => clearInterval(timer);
  }, [pulling]);

  const [saving, setSaving] = useState(false);
  const save = async () => {
    if (!provider) return;
    setSaving(true);
    try {
      const result = await api.configureModel(provider.id, key ? key : null, provider.base_url_editable ? url : null);
      await props.reload();
      setKey("");
      props.notify(result.ready ? "ok" : "error", result.ready
        ? `${provider.label}: connected. The settings are saved and used every time you open the tool.`
        : `${provider.label}: settings saved, but not ready yet - ${result.reason}`);
    } catch (e) { props.notify("error", (e as Error).message); }
    finally { setSaving(false); }
  };
  const disconnect = async () => {
    if (!provider) return;
    try {
      await api.disconnectModel(provider.id);
      await props.reload();
      setKey("");
      props.notify("ok", `${provider.label}: disconnected; the saved key was removed from this computer.`);
    } catch (e) { props.notify("error", (e as Error).message); }
  };
  const setup = provider?.setup ?? {};
  const pull = async (model: string) => {
    try { await api.pullModel(model); await props.reload(); } catch (e) { props.notify("error", (e as Error).message); }
  };

  return (
    <Modal title="AI models" icon={<Bot size={18} />} onClose={props.onClose} wide footer={<button className="btn primary" onClick={props.onClose}>Done</button>}>
      <div className="tabs">
        {props.providers.map((p) => (
          <button key={p.id} className={`tab ${tab === p.id ? "active" : ""}`} onClick={() => setTab(p.id)}>
            <span className={`dot ${p.ready ? "ok" : "off"}`} /> {p.label}
          </button>
        ))}
      </div>
      {provider && (
        <div className="dialog-section">
          <p className="muted">{provider.description}</p>
          {!provider.ready && <div className="notice warn">{provider.reason}</div>}
          {provider.ready && provider.needs_api_key && (
            <div className="notice ok"><CheckCircle2 size={14} /> Connected{provider.key_source === "saved"
              ? ` - API key ${provider.key_hint} is saved on this computer and used every time the tool opens.`
              : ` - using the ${provider.api_key_env} environment variable.`}</div>
          )}

          {setup.steps && setup.steps.length > 0 && (
            <details className="setup-guide" open={!provider.ready}>
              <summary>How to connect {provider.label}</summary>
              {setup.intro && <p>{setup.intro}</p>}
              <ol>{setup.steps.map((step, i) => <li key={i}>{step}</li>)}</ol>
              {setup.links && setup.links.length > 0 && (
                <p className="setup-links">{setup.links.map((l) => (
                  <a key={l.url} href={l.url} target="_blank" rel="noreferrer"><ExternalLink size={12} /> {l.label}</a>
                ))}</p>
              )}
              {setup.notes && setup.notes.length > 0 && (
                <ul className="muted small">{setup.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
              )}
            </details>
          )}

          {(provider.needs_api_key || provider.base_url_editable) && (
            <div className="form-grid">
              {provider.base_url_editable && (
                <label>Server address
                  <input className="input mono" value={url} onChange={(e) => setUrl(e.target.value)} spellCheck={false} />
                </label>
              )}
              {provider.needs_api_key && (
                <label>API key {provider.has_api_key && <span className="badge ok">set {provider.key_hint}</span>}
                  <input className="input mono" type="password" value={key} onChange={(e) => setKey(e.target.value)}
                    placeholder={provider.has_api_key ? "•••••••• (leave empty to keep)" : `paste your key${provider.api_key_env ? `, or set ${provider.api_key_env} before starting` : ""}`} autoComplete="off" />
                </label>
              )}
              <div>
                <button className="btn primary" onClick={save} disabled={saving}>
                  {saving && <Loader2 size={13} className="spin" />} {provider.needs_api_key ? "Save & connect" : "Save"}
                </button>{" "}
                {provider.key_source === "saved" && <button className="btn" onClick={disconnect} disabled={saving}><Unplug size={13} /> Disconnect</button>}{" "}
                <span className="muted">Saved on this computer and used every time the tool opens{provider.needs_api_key ? ", until you disconnect" : ""}.</span>
              </div>
            </div>
          )}

          {provider.id === "open-models" ? (
            <table className="table catalog">
              <thead><tr><th>Model</th><th>Runs</th><th>Size</th><th>License</th><th /></tr></thead>
              <tbody>
                {provider.models.map((m) => {
                  const meta = m.meta ?? {};
                  const pullState = meta.pull;
                  return (
                    <tr key={m.id}>
                      <td>
                        <b>{m.label}</b> <span className="muted">{meta.maker} · {meta.released}</span>
                        <div className="muted">{meta.note}</div>
                        <code className="tagname">{m.id}</code>
                      </td>
                      <td>{meta.runs === "cloud" ? <span className="badge"><Cloud size={12} /> Ollama cloud</span> : <span className="badge"><HardDrive size={12} /> This machine</span>}</td>
                      <td>{meta.size}</td>
                      <td>{meta.license}</td>
                      <td className="right">
                        {meta.installed ? <span className="badge ok"><CheckCircle2 size={12} /> Ready</span>
                          : pullState?.status === "running" ? <span className="badge"><Loader2 size={12} className="spin" /> {pullState.percent}%</span>
                          : <button className="btn sm" disabled={!provider.ready} onClick={() => pull(m.id)} title={pullState?.status === "error" ? pullState.detail : "Download through Ollama"}>
                              <Download size={13} /> {meta.runs === "cloud" ? "Enable" : "Download"}
                            </button>}
                        {pullState?.status === "error" && <div className="err-text">{pullState.detail}</div>}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          ) : (
            <div>
              <div className="group-label">Available models</div>
              {provider.models.length === 0 ? <div className="empty">No models found{provider.id === "ollama" ? " - pull one with 'ollama pull <name>'" : ""}.</div>
                : <div className="chips">{provider.models.slice(0, 60).map((m) => <span key={m.id} className="chip static">{m.label}</span>)}</div>}
            </div>
          )}
          {provider.id === "open-models" && (
            <p className="muted small">
              These models need <a href="https://ollama.com/download" target="_blank" rel="noreferrer">Ollama</a> running on the server address above.
              Local models are downloaded once; cloud models are open-weight models hosted by Ollama and need <code>ollama signin</code> plus
              usage credits or a paid plan (<a href="https://ollama.com/plans" target="_blank" rel="noreferrer">ollama.com/plans</a>).
              The list lives in <code>backend/model_catalog.json</code>.
            </p>
          )}
        </div>
      )}
    </Modal>
  );
}

export function BuildDialog(props: { settings: BuildSettings; health: Health | null; onSave: (s: BuildSettings) => void; onClose: () => void }) {
  const [s, setS] = useState(props.settings);
  const set = <K extends keyof BuildSettings>(k: K, v: BuildSettings[K]) => setS((old) => ({ ...old, [k]: v }));
  const tc = props.health?.toolchain ?? {};
  return (
    <Modal title="Build settings" icon={<Settings2 size={18} />} onClose={props.onClose}
      footer={<><button className="btn" onClick={props.onClose}>Cancel</button><button className="btn primary" onClick={() => { props.onSave(s); props.onClose(); }}>Save</button></>}>
      <div className="toolchain">
        {(["cxx", "cc", "gcov", "git", "googletest"] as const).map((k) => (
          <span key={k} className={`badge ${tc[k] ? "ok" : "bad"}`} title={tc[k] ?? "not found"}><Wrench size={11} /> {k === "cxx" ? "C++ compiler" : k === "cc" ? "C compiler" : k === "googletest" ? `GoogleTest${tc[k] ? "" : " (downloaded on first run)"}` : k}</span>
        ))}
      </div>
      <div className="form-grid two">
        <label>C++ compiler<input className="input mono" value={s.cxx} onChange={(e) => set("cxx", e.target.value)} /></label>
        <label>C compiler<input className="input mono" value={s.cc} onChange={(e) => set("cc", e.target.value)} /></label>
        <label>gcov program<input className="input mono" value={s.gcov} onChange={(e) => set("gcov", e.target.value)} /></label>
        <label>C++ standard
          <select className="input" value={s.cxx_std} onChange={(e) => set("cxx_std", e.target.value)}>
            {["c++11", "c++14", "c++17", "c++20", "c++23"].map((v) => <option key={v}>{v}</option>)}
          </select>
        </label>
        <label className="span2">Extra include folders <span className="muted">(relative to the project, separated by spaces)</span>
          <input className="input mono" value={s.include_dirs} onChange={(e) => set("include_dirs", e.target.value)} placeholder="third_party/include generated" /></label>
        <label className="span2">Extra compiler and linker flags
          <input className="input mono" value={s.extra_flags} onChange={(e) => set("extra_flags", e.target.value)} placeholder="-DMY_DEFINE=1 -lm" /></label>
        <label className="span2">Leave out of the build <span className="muted">(file patterns, e.g. tools/* legacy/*.cpp)</span>
          <input className="input mono" value={s.exclude} onChange={(e) => set("exclude", e.target.value)} /></label>
        <label>Project sources to compile
          <select className="input" value={s.build_scope} onChange={(e) => set("build_scope", e.target.value as "all" | "targets")}>
            <option value="all">All source files (recommended)</option>
            <option value="targets">Only the files of the targets</option>
          </select>
        </label>
        <label>Test run time limit (seconds)
          <input className="input" type="number" min={5} max={3600} value={s.test_timeout} onChange={(e) => set("test_timeout", Number(e.target.value) || 120)} /></label>
        <label>Repair rounds <span className="muted">(times the AI may fix its tests)</span>
          <input className="input" type="number" min={0} max={20} value={s.max_rounds} onChange={(e) => set("max_rounds", Math.max(0, Math.min(20, Number(e.target.value) || 0)))} /></label>
      </div>
      <p className="muted small">Files with <code>main()</code> and existing test folders are left out automatically. Every folder that contains headers is on the include path.</p>
    </Modal>
  );
}
