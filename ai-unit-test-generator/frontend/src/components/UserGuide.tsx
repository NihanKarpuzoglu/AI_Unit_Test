/*
 * File:    frontend/src/components/UserGuide.tsx
 * Project: AI Unit Test Generator
 * Purpose: The in-app user guide. Opens from the "User guide" button in
 *          the top bar (and automatically on the first visit).
 */
import { useState, type ReactNode } from "react";
import { BookOpen } from "lucide-react";
import { Modal } from "./ui";

const SECTIONS: { id: string; title: string; body: ReactNode }[] = [
  {
    id: "overview", title: "Overview",
    body: (
      <>
        <p>This tool writes <b>GoogleTest</b> unit tests for C and C++ code with the help of an AI model. It builds and runs the tests itself, measures line coverage with <b>gcov</b>, and lets the AI repair its tests until your goals are reached. You see the tests only after they were built and run.</p>
        <ol>
          <li><b>Project</b> - choose the folder of your project.</li>
          <li><b>Target list</b> - add the source files, classes and functions you want tests for.</li>
          <li><b>Generate</b> - set the goals, pick a model and press <i>Generate test cases</i>.</li>
          <li><b>Preview</b> - read and edit the tests, run them again, then <i>Confirm</i> to save them. <i>Save result to database</i> keeps the run's numbers for comparing runs later.</li>
        </ol>
        <p>There are two ways to pick what to test: the <b>source code based</b> option works on the files as they are on disk; the <b>difference based</b> option works on what changed between git commits.</p>
        <p><b>Moving between steps:</b> the four step names at the top are buttons. Click one to go back to that step - for example from the preview to the <b>Target list</b>, and then to <b>Preview</b> again without generating anew. <b>Generate</b> shows the progress and log of the last generation. A step you have not reached yet is greyed out.</p>
        <p><b>Column widths:</b> on every page you can drag the border between two columns (the mouse pointer turns into a ↔ arrow) to make one column wider and its neighbour narrower. This also works between the code and its outline, and between the base and target halves of the difference view. Double-click a border to restore the default widths. On the preview page each section can also be collapsed to a narrow strip (see "Preview, edit and confirm"). Your widths and collapsed sections are kept while you move between steps; restarting the tool or opening another project starts again with the default layout.</p>
      </>
    ),
  },
  {
    id: "project", title: "1. Choose a project",
    body: (
      <>
        <p>Press <b>Choose project folder</b> and select the root folder of your project in the Windows folder dialog. Projects inside WSL can be chosen too, under <b>Linux</b> in the dialog's navigation pane (paths like <code>{"\\\\wsl.localhost\\Ubuntu\\home\\you\\project"}</code>). If the folder contains <code>.git</code>, the difference based option becomes available.</p>
        <p>If the chosen folder contains <code>.git</code>, the checkbox <b>Difference based (git commits)</b> becomes available. Leave it unchecked to use the source code based option.</p>
        <p>The tool remembers the last project you opened.</p>
      </>
    ),
  },
  {
    id: "source", title: "2a. Source code based option",
    body: (
      <>
        <p>The left panel shows <b>all files</b> of the project. Click a file to view it in the middle. For source files (<code>.cpp .hpp .c .h</code>) the <b>Classes and functions</b> outline appears next to the code; clicking an entry jumps to it.</p>
        <p>Add things to the target list with the <b>+</b> buttons:</p>
        <ul>
          <li>next to a source file in the file list, or <b>Add file to targets</b> above the code - the whole file;</li>
          <li>next to a class or a function in the outline - only that class or function.</li>
        </ul>
        <p>To test the whole project, tick <b>Select all source files</b> at the top of the file list: every source file goes into the target list. Untick it to take them out again. The box is half-ticked when only some source files are in the list; the number next to it shows how many.</p>
        <p>The project's own <b>test files are left out</b> of this checkbox - you want tests for your code, not for your tests. They are detected automatically and tagged <span className="badge">test</span> in the list: files in a test folder (<code>test</code>, <code>tests</code>, <code>unittests</code>, …), files named like <code>test_foo.cpp</code>, <code>foo_test.cpp</code> or <code>FooTest.cpp</code>, and files that include a test framework such as GoogleTest or Catch2. You can still add a test file by hand with its + button.</p>
        <p>The <b>search bar</b> finds source files, classes and functions by name anywhere in the project. Results have the same + buttons. A ✓ means the item is already in the list; click it to remove the item.</p>
      </>
    ),
  },
  {
    id: "diff", title: "2b. Difference based option",
    body: (
      <>
        <p>Tick <b>Difference based (git commits)</b>. A second bar appears:</p>
        <ul>
          <li><b>Branch</b> - the branch whose commits are listed.</li>
          <li><b>Target commit</b> - the commit you want to test (newest by default).</li>
          <li><b>Base commit</b> - an older commit of the branch to compare with. Leave it on <i>Previous commit (default)</i> to test the changes of one commit, or pick an older one to cover several commits at once.</li>
        </ul>
        <p>The left panel now lists only the <b>files that differ</b>, with their status (A added, M modified, D deleted, R renamed) and the changed classes and functions under each file. Click a file to see the <b>base version on the left and the target version on the right</b>, with changes highlighted.</p>
        <p>Add changed source files, classes or functions with the + buttons, or tick <b>Add all differences to the target list</b> to add every changed source file except test files (tagged <span className="badge">test</span>). The search bar searches only inside the differences.</p>
        <p>Tests are built against the code <b>as it is in the target commit</b>, even if another commit is checked out.</p>
      </>
    ),
  },
  {
    id: "targets", title: "3. The target list",
    body: (
      <>
        <p>The target list (top right) is a tree: file, then class, then function. Names are shown in full, for example <code>A::B::C()</code> for function C of class B in namespace A.</p>
        <ul>
          <li>Use the arrows to expand or collapse an item, or the two buttons in the header to expand or collapse everything.</li>
          <li>Expanding a whole file or a class shows what it contains (in grey).</li>
          <li>The <b>✕</b> removes an item; the bin removes everything.</li>
          <li>Click a name to open it in the viewer.</li>
        </ul>
        <p>Pass rate and coverage are measured over this list only. A declaration in a header also counts its definition in the <code>.cpp</code>/<code>.c</code> file, and a class counts all its member functions.</p>
      </>
    ),
  },
  {
    id: "goals", title: "4. Goals and AI model",
    body: (
      <>
        <p><b>Pass rate goal</b> - share of the generated tests that must pass. Empty means <b>100 %</b>.</p>
        <p><b>Coverage goal</b> - line coverage of the target list that must be reached. Empty means <b>85 %</b>.</p>
        <p><b>Additional request to the model</b> (optional) - your own instructions, for example "use parameterized tests" or "test the error paths first". They are sent with every request to the model, the first version and each repair, and stored with a result you save to the results database. The tool's fixed rules (one GoogleTest file, no <code>main()</code>) still apply.</p>
        <p><b>AI model</b> - choose a connector and a model. Press <b>Manage</b> to set things up:</p>
        <ul>
          <li><b>Open-source models (top 10)</b> - ten current open-source coding models served through <a href="https://ollama.com/download" target="_blank" rel="noreferrer">Ollama</a>. "This machine" models are downloaded with one click (check the size first). "Ollama cloud" models are too large for a PC and are hosted by Ollama; run <code>ollama signin</code> once and add usage credits or a paid plan at <a href="https://ollama.com/plans" target="_blank" rel="noreferrer">ollama.com/plans</a> (a free account is refused).</li>
          <li><b>Ollama (local)</b> - any other model you pulled with Ollama, for example a smaller coding model such as <code>qwen2.5-coder:7b</code> for a PC with a small graphics card. README section 2 "A local model on an ordinary PC" explains how to give it enough context.</li>
          <li><b>OpenAI-compatible</b> - enter an API key (and server address if needed).</li>
          <li><b>Anthropic Claude</b> - connect once with an Anthropic API key:
            <ol>
              <li>Sign in at the <a href="https://platform.claude.com/" target="_blank" rel="noreferrer">Claude Console</a> and add credits or a payment method under <i>Settings &gt; Billing</i>.</li>
              <li>Under <i>Settings &gt; <a href="https://platform.claude.com/settings/keys" target="_blank" rel="noreferrer">API keys</a></i> press <b>Create key</b> and copy it (it starts with <code>sk-ant-</code>; it is shown only once).</li>
              <li>In <i>Manage &gt; Anthropic Claude</i> paste the key and press <b>Save &amp; connect</b>. The key is checked, and the dot turns green.</li>
              <li>Choose a model, e.g. <b>Claude Opus 5.5</b>.</li>
            </ol>
            The key is saved on this computer (encrypted for your Windows account), so Claude stays connected every time you open the tool. <b>Disconnect</b> removes it. A Claude Pro/Max chat subscription does not include API access; the API is billed separately in the Console.
          </li>
          <li><b>Offline demo (no AI)</b> - writes simple smoke tests without any AI, to try the tool.</li>
        </ul>
        <p>The gear button opens <b>Build settings</b>: compiler, C++ standard, extra include folders and flags, and the number of repair rounds (5 by default).</p>
      </>
    ),
  },
  {
    id: "generate", title: "5. Generate",
    body: (
      <>
        <p>Press <b>Generate test cases</b>. The tool then:</p>
        <ol>
          <li>compiles your project with gcov instrumentation (files with <code>main()</code> and your project's own test files are left out);</li>
          <li>asks the model for one test file per source unit;</li>
          <li>builds and runs the tests and takes coverage;</li>
          <li>if a goal is missed, sends compiler errors, failing tests and uncovered lines back to the model and repeats.</li>
        </ol>
        <p>The preview opens as soon as both goals are met. If they are still missed after the repair rounds, the preview opens with the <b>current result and a notice</b> telling you what is missing. You can press <b>Cancel</b> at any time.</p>
        <p>While the tests are generated you can look at other steps with the step names at the top; click <b>Generate</b> to come back. A second generation can start only after the first one has finished. If it finishes while you are on another step, click <b>Preview</b> to open the result.</p>
      </>
    ),
  },
  {
    id: "preview", title: "6. Preview, edit and confirm",
    body: (
      <>
        <p>The preview page shows the pass rate, the coverage of the targets and the build state, then three sections side by side: <b>Target code</b> on the left, <b>Test code</b> (the test files in an editor) in the middle and the test cases with their tabs on the right:</p>
        <ul>
          <li><b>Target code</b> - the source of every target file with its line coverage. The gutter shows how often each line ran; <span style={{ background: "var(--cov-hit-bg)" }}>green</span> lines are covered, <span style={{ background: "var(--cov-miss-bg)" }}>red</span> lines are not.</li>
          <li><b>Tests</b> - every test with its result. <b>Click a test</b> to jump to the first target line it covers: the lines that test covers turn <span style={{ background: "var(--cov-sel-bg)" }}>blue</span>, lines covered only by other tests stay green. Click it again to clear. The arrow shows why a failed test failed; the file:line link jumps to the test in the editor.</li>
          <li><b>Coverage</b> - coverage per target and the line numbers not covered yet.</li>
          <li><b>Build</b> - compiler and linker messages and the activity log.</li>
          <li><b>History</b> - results and time of every round and every run of yours (hover the time to see the model's share).</li>
        </ul>
        <p><b>Arranging the page:</b> drag the borders between the sections to change their widths. The collapse button (→|←) at the right end of a section's header shrinks it to a narrow strip with its name, and the other sections get its room; click the strip to open it again. One section always stays open, and a collapsed editor keeps your edits. <b>Hide summary</b> at the top right folds away the three cards (their numbers stay in the banner) to make the sections taller.</p>
        <p>You can <b>edit the tests</b> freely. Press <b>Run &amp; take coverage</b> to build and run them with your edits and refresh all results; repeat as often as you like. A dot on a tab marks a file edited since the last run.</p>
        <p><b>Save tests to</b> shows the folder for the test files. The default is <code>tests/ai_generated</code> inside the project; use <b>Browse</b> to pick or create another one.</p>
        <p>Press <b>Confirm</b> to save. The folder receives the test files with your edits, a <code>CMakeLists.txt</code> to build them, <code>TEST_REPORT.md</code> and <code>coverage_report.json</code>. Existing files are replaced only after you agree.</p>
        <p>Press <b>Save result to database</b> to keep this run for later comparison. It stores the project and target size, the model, your additional request, the time of each round, the pass and fail counts, the coverage and the names of the failed tests, plus an optional note. The result shown on the page is saved: after <b>Run &amp; take coverage</b> it includes your edits (marked as edited), and edits not run yet are left out. The button then reads <b>Saved as run #N</b>; pressing it again updates that row. README section 3 "Results database" lists every column.</p>
      </>
    ),
  },
  {
    id: "trouble", title: "Troubleshooting",
    body: (
      <>
        <ul>
          <li><b>"Ollama is not reachable"</b> - install and start Ollama, or change the server address under <i>Manage</i>.</li>
          <li><b>"Add usage credits or subscribe"</b> - Ollama cloud models need credits or a paid plan on <a href="https://ollama.com/plans" target="_blank" rel="noreferrer">ollama.com/plans</a>, or use a local model.</li>
          <li><b>"llama-server process has terminated"</b> - Ollama could not load the model. If <code>%LOCALAPPDATA%\Ollama\server.log</code> shows <code>device lost</code>, the graphics driver crashed: run the model on the processor only (README section 2, "Older graphics cards") or update the driver.</li>
          <li><b>A target file "did not compile and is left out"</b> - add missing include folders, defines or libraries in <i>Build settings</i>.</li>
          <li><b>Link errors about missing symbols</b> - the project needs a library: add <code>-l…</code> flags in <i>Build settings</i>.</li>
          <li><b>Coverage shows n/a</b> - the target has no executable lines in the build (for example a header with only declarations whose implementation is missing).</li>
          <li><b>First run is slow</b> - GoogleTest is downloaded and compiled once if it is not installed.</li>
          <li><b>Goals never met</b> - lower the goal, raise the repair rounds, choose a stronger model, or finish the tests by hand in the preview.</li>
        </ul>
      </>
    ),
  },
];

export default function UserGuide({ onClose }: { onClose: () => void }) {
  const [active, setActive] = useState(SECTIONS[0].id);
  const section = SECTIONS.find((s) => s.id === active)!;
  const index = SECTIONS.indexOf(section);
  return (
    <Modal title="User guide" icon={<BookOpen size={18} />} onClose={onClose} wide
      footer={
        <>
          <button className="btn" disabled={index === 0} onClick={() => setActive(SECTIONS[index - 1].id)}>Previous</button>
          <span className="grow" />
          {index < SECTIONS.length - 1
            ? <button className="btn primary" onClick={() => setActive(SECTIONS[index + 1].id)}>Next: {SECTIONS[index + 1].title}</button>
            : <button className="btn primary" onClick={onClose}>Start using the tool</button>}
        </>
      }>
      <div className="guide">
        <nav>
          {SECTIONS.map((s) => (
            <button key={s.id} className={active === s.id ? "active" : ""} onClick={() => setActive(s.id)}>{s.title}</button>
          ))}
        </nav>
        <article>
          <h3>{section.title}</h3>
          {section.body}
        </article>
      </div>
    </Modal>
  );
}
