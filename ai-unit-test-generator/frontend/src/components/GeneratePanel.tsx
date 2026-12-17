/*
 * File:    frontend/src/components/GeneratePanel.tsx
 * Project: AI Unit Test Generator
 * Purpose: Right panel, lower part: pass/fail rate goal, coverage rate
 *          goal, the optional additional request to the model, AI model
 *          chooser and the button that starts the generation of test cases.
 */
import { Bot, Play, Settings2, SlidersHorizontal } from "lucide-react";
import type { Provider } from "../types";

interface Props {
  passGoal: string;
  coverageGoal: string;
  setPassGoal: (v: string) => void;
  setCoverageGoal: (v: string) => void;
  userRequest: string;
  setUserRequest: (v: string) => void;
  defaults: { pass_goal: number; coverage_goal: number };
  providers: Provider[];
  provider: string;
  model: string;
  setProvider: (id: string) => void;
  setModel: (id: string) => void;
  openModels: () => void;
  openBuild: () => void;
  canGenerate: boolean;
  why: string;
  onGenerate: () => void;
  starting: boolean;
}

const clean = (v: string) => v.replace(/[^0-9.]/g, "").slice(0, 6);

export default function GeneratePanel(p: Props) {
  const provider = p.providers.find((x) => x.id === p.provider);
  const known = provider?.models.some((m) => m.id === p.model);
  const meta = provider?.models.find((m) => m.id === p.model)?.meta;
  return (
    <section className="panel generate">
      <div className="goal-grid">
        <label title="Share of generated tests that must pass. Empty = 100 %.">
          Pass rate goal
          <div className="input-suffix">
            <input className="input" inputMode="decimal" value={p.passGoal} placeholder={String(p.defaults.pass_goal)} onChange={(e) => p.setPassGoal(clean(e.target.value))} aria-label="Pass rate goal in percent" />
            <span>%</span>
          </div>
        </label>
        <label title="Line coverage (gcov) of the target list that must be reached. Empty = 85 %.">
          Coverage goal
          <div className="input-suffix">
            <input className="input" inputMode="decimal" value={p.coverageGoal} placeholder={String(p.defaults.coverage_goal)} onChange={(e) => p.setCoverageGoal(clean(e.target.value))} aria-label="Coverage goal in percent" />
            <span>%</span>
          </div>
        </label>
      </div>

      <label className="request-box" title="Sent to the model with every prompt (first version and repairs) and stored with a saved result. Leave empty for none.">
        <span>Additional request to the model <span className="muted">(optional)</span></span>
        <textarea className="input" rows={2} maxLength={4000} value={p.userRequest} onChange={(e) => p.setUserRequest(e.target.value)}
          placeholder="For example: use parameterized tests, or test the error paths first" aria-label="Additional request to the model" />
      </label>

      <div className="model-box">
        <div className="model-head">
          <Bot size={15} /> <b>AI model</b>
          <span className="grow" />
          <button className="link-btn" onClick={p.openModels}><SlidersHorizontal size={13} /> Manage</button>
        </div>
        <select className="input" value={p.provider} onChange={(e) => p.setProvider(e.target.value)} aria-label="AI connector">
          {p.providers.map((x) => <option key={x.id} value={x.id}>{x.label}{x.ready ? "" : "  (setup needed)"}</option>)}
        </select>
        {provider && provider.models.length > 0 && (
          <select className="input" value={known ? p.model : "__custom"} onChange={(e) => p.setModel(e.target.value === "__custom" ? "" : e.target.value)} aria-label="Model">
            {provider.models.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}{m.meta ? ` - ${m.meta.runs === "cloud" ? "cloud" : m.meta.installed ? "installed" : "not downloaded"}` : ""}
              </option>
            ))}
            {provider.allow_custom_model && <option value="__custom">Other model ID…</option>}
          </select>
        )}
        {provider?.allow_custom_model && (!known || provider.models.length === 0) && (
          <input className="input mono" value={p.model} placeholder="Model ID" onChange={(e) => p.setModel(e.target.value)} spellCheck={false} />
        )}
        {meta?.note && <div className="muted small">{meta.note} {meta.size ? `(${meta.size})` : ""}</div>}
        {provider && !provider.ready && <div className="notice warn small">{provider.reason}. <button className="link-btn" onClick={p.openModels}>Open setup</button></div>}
      </div>

      <div className="gen-row">
        <button className="btn icon-only" onClick={p.openBuild} title="Build settings (compiler, flags, repair rounds)"><Settings2 size={16} /></button>
        <button className="btn primary big grow" disabled={!p.canGenerate || p.starting} onClick={p.onGenerate} title={p.why}>
          <Play size={16} /> {p.starting ? "Starting…" : "Generate test cases"}
        </button>
      </div>
      {!p.canGenerate && p.why && <div className="muted small center">{p.why}</div>}
    </section>
  );
}
