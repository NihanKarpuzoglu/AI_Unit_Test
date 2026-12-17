<!--
  File:    README.md
  Project: AI Unit Test Generator
  Purpose: What the tool does, how to install and start the Windows desktop
           application, how to add AI models, and how the code is organised.
-->

# AI Unit Test Generator

A Windows desktop application that writes **GoogleTest** unit tests for C and C++ code with an AI model, builds and runs
them, measures line coverage with **gcov**, and lets the model repair its own tests until your pass-rate and
coverage goals are reached. You pick what to test in an interactive GUI, review and edit the result on a
preview page, and save it into your project.

- Two ways to choose what to test: **source code based** (files on disk) and **difference based** (git commits).
- Targets can be source files (`.cpp .hpp .c .h`), classes or single functions.
- Ten current **open-source models ship out of the box**; any other model can be plugged in.
- Results are shown only after the tests were really built and run.
- A **user guide is built into the app** (button "User guide", top right).

---

## 1. Install and start (Windows)

### What you need

| Needed | Why | Notes |
| --- | --- | --- |
| Windows 10 or 11 with **Edge WebView2** | draws the app window | part of Windows 11; for Windows 10: <https://developer.microsoft.com/microsoft-edge/webview2/> |
| Python 3.10 or newer | runs the app | <https://www.python.org/downloads/> |
| GCC 9 or newer (`g++`, `gcc`, `gcov`) | builds the tests, takes coverage | e.g. MSYS2: `pacman -S mingw-w64-ucrt-x86_64-gcc`, with `C:\msys64\ucrt64\bin` (or wherever MSYS2 is installed) on `PATH` |
| git | difference based option | optional otherwise; Git for Windows |
| GoogleTest | test framework | found in the compiler's folder if installed (`pacman -S mingw-w64-ucrt-x86_64-gtest`); otherwise downloaded and compiled once on the first run |
| Ollama | serves the shipped open-source models | optional if you use another connector; <https://ollama.com/download> (an Ollama running in WSL is reachable too) |

Node.js is **not** needed to run the app; the built GUI is included in `frontend/dist`.

### Start

Double-click **`run.bat`**.

The first start creates a Python environment in `%LOCALAPPDATA%\AIUnitTestGenerator\venv` and installs the
packages (about a minute); later starts open the window directly, and reinstall only when `requirements.txt`
changed. `run.bat` also works when the app folder is inside WSL (`\\wsl.localhost\...`).

The window is a normal desktop app and nothing is reachable from the network. The GUI calls the Python engine
through the window's JavaScript bridge (no HTTP API); only the GUI's own files (`frontend/dist`) are handed to
the window by pywebview's small file server on `127.0.0.1`. If the app cannot start, a message box says why
and the details are written to `%LOCALAPPDATA%\AIUnitTestGenerator\error.log`.

Options (pass them to `run.bat` or `run.py`): `--debug` enables the developer tools (F12).

### Projects inside WSL

Projects stored in WSL can be opened directly: in the folder dialog choose **Linux** in the navigation pane,
or paste a path such as `\\wsl.localhost\Ubuntu-24.04\home\you\project`. The Windows toolchain (MSYS2) builds
them; this is slower than a project on a Windows drive, because every file is read through the WSL share.

### Without run.bat

```bat
py -3 -m venv %LOCALAPPDATA%\AIUnitTestGenerator\venv
%LOCALAPPDATA%\AIUnitTestGenerator\venv\Scripts\pip install -r requirements.txt
%LOCALAPPDATA%\AIUnitTestGenerator\venv\Scripts\pythonw run.py
```

### Try it with the sample project

```bat
python scripts\create_sample_project.py sample_project
```

This creates a small C/C++ project with four git commits. Open it in the app with **Choose project folder**.
To try everything without any AI, choose the connector **Offline demo (no AI)**.

### Settings (environment variables)

| Variable | Default | Meaning |
| --- | --- | --- |
| `AIUTG_DATA_DIR` | `%LOCALAPPDATA%\AIUnitTestGenerator` | job build folders, the GoogleTest cache and the window's saved settings |
| `AIUTG_GTEST_ROOT` | empty | prefix of an existing GoogleTest install |
| `AIUTG_CXX`, `AIUTG_CC`, `AIUTG_GCOV` | `g++`, `gcc`, `gcov` | default toolchain |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server for the open-source models |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL` | | OpenAI-compatible connector |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL` | | Anthropic Claude connector (alternative to saving the key in the GUI) |
| `AIUTG_SETTINGS_FILE` | `<data dir>\model_settings.json` | where the connector settings saved in the GUI are kept |
| `AIUTG_RESULTS_DB` | `<data dir>\results.db` | the results database (runs saved with **Save result to database**) |

---

## 2. AI models

### Shipped open-source models (top 10)

Selected on 2026-11-15 from the newest open-weight releases by their published coding benchmark results
(there is no current public benchmark that ranks these models on C/C++ unit test generation specifically,
so coding benchmarks are the closest evidence). All ten are in the Ollama library and are served through Ollama.

| Model | Maker | Released | Runs on | Size | License | Ollama name |
| --- | --- | --- | --- | --- | --- | --- |
| Kimi K3.1 Pro | Moonshot AI | Oct 2026 | Ollama cloud | 3T-class | Kimi (custom) | `kimi-k3.1-pro:cloud` |
| DeepSeek V4.1 Flash | DeepSeek | Sep 2026 | Ollama cloud | 552B | MIT | `deepseek-v4.1-flash:cloud` |
| GLM-5.3 | Z.ai | Sep 2026 | Ollama cloud | 753B | GLM-5.3 (custom) | `glm-5.3:cloud` |
| MiniMax M3.1 Flash | MiniMax | Oct 2026 | Ollama cloud | 428B | MiniMax Community | `minimax-m3.1-flash:cloud` |
| DeepSeek V4 Pro | DeepSeek | Jun 2026 | Ollama cloud | 1.6T | MIT | `deepseek-v4-pro:cloud` |
| Beam | Reflection | Oct 2026 | Ollama cloud | 501B | Apache 2.0 | `beam:cloud` |
| Qwen3.8 Flash Next | Alibaba | Sep 2026 | this machine | 125B, ~105-120 GB | Qwen Community 1.0 | `qwen3.8-flash-next` |
| Nemotron 3.5 Super 120B | NVIDIA | Oct 2026 | this machine | ~80-90 GB | OpenMDW 1.1 | `nemotron-3.5-super:120b` |
| Qwen3.8 27B | Alibaba | Aug 2026 | this machine | ~18 GB | Apache 2.0 | `qwen3.8:27b` |
| Laguna XS 2.1 | Laguna | Jul 2026 | this machine | ~19 GB | OpenMDW 1.1 | `laguna-xs-2.1` |

- "This machine" models are downloaded with one click in **AI model > Manage** (or `ollama pull <name>`).
  For a normal PC with a 24 GB GPU or a 32 GB Mac, start with **Qwen3.8 27B**.
- "Ollama cloud" models are open-weight models far too large for a PC; Ollama hosts them. Run `ollama signin` once
  and add usage credits or a paid plan at [ollama.com/plans](https://ollama.com/plans). A free Ollama account is
  refused with "Add usage credits or subscribe" (checked in December 2026).
  Their weights are public, so you can also serve them yourself and connect through the OpenAI-compatible connector.
- The list is the file `backend/model_catalog.json`. Edit it to add, remove or rename models.

### Other connectors

| Connector | Use it for |
| --- | --- |
| Ollama (local) | any other model you pulled with Ollama |
| OpenAI-compatible | OpenAI, Azure OpenAI, vLLM, LM Studio, OpenRouter, llama.cpp server, ... (set base URL and key) |
| Anthropic Claude | Claude models (Opus 5.5, Sonnet 5.5, Haiku 5.5, ...) with an Anthropic API key - see below |
| Offline demo (no AI) | trying the tool: writes simple smoke tests from the function signatures |

### A local model on an ordinary PC

The "this machine" models above need 18 GB or more of graphics memory. On a PC with a small graphics card (or
none), download a smaller coding model and pick it under **Ollama (local)**:

```powershell
ollama pull qwen2.5-coder:7b        # about 4.7 GB
```

- **Give it more context.** With a small graphics card Ollama gives a model only 4,096 tokens of context and cuts
  off the start of a longer prompt without warning, which drops the tool's instructions. Larger targets and repair
  rounds need more. Create a variant with a larger context (it reuses the downloaded model, nothing is downloaded
  again) and pick that one:

  ```powershell
  "FROM qwen2.5-coder:7b`nPARAMETER num_ctx 16384" | Set-Content Modelfile
  ollama create qwen2.5-coder:7b-16k -f Modelfile
  ```

- **Older graphics cards.** If generation stops with `llama-server process has terminated` and Ollama's log
  (`%LOCALAPPDATA%\Ollama\server.log`) shows `device lost`, the graphics driver crashed while loading the model.
  Add the line `PARAMETER num_gpu 0` to the Modelfile so the model runs on the processor only, or update the
  graphics driver.
- **What to expect.** On a laptop with an Intel i7-8750H, running on the processor only, `qwen2.5-coder:7b` wrote
  13 tests for `src/math_utils.c` of the sample project in 19 minutes (4 rounds of about 3-5 minutes): 12 passed
  and line coverage was 90%. The failing test had a wrong expectation that the model did not fix. Small models
  write weaker tests than the large ones; review them on the preview page.

### Connecting Anthropic Claude

A new installation is **not connected** to Claude. Connect it once; after that it stays connected every time
the tool is opened.

1. Sign in (or sign up) at the [Claude Console](https://platform.claude.com/) and add credits or a payment
   method under **Settings > Billing**. API usage is billed per token
   ([prices](https://platform.claude.com/docs/en/about-claude/pricing)).
2. Under **Settings > [API keys](https://platform.claude.com/settings/keys)** press **Create key**, name it
   (for example "AI Unit Test Generator") and copy it. It starts with `sk-ant-` and is shown only once.
3. In the tool open **AI model > Manage > Anthropic Claude**, paste the key and press **Save & connect**.
   The key is checked with Anthropic first; a rejected key is not saved. The dot next to the tab turns green.
4. Pick **Anthropic Claude** as the connector and choose a model. **Claude Opus 5.5** is recommended.

Good to know:

- A **Claude Pro / Max / Team / Enterprise chat subscription** (claude.ai, the Claude app) does **not** include
  API access. The API has its own billing and keys in the Claude Console.
- The key is saved in `%LOCALAPPDATA%\AIUnitTestGenerator\model_settings.json`, outside the installation folder.
  On Windows it is encrypted with DPAPI for the current Windows account, so other accounts and other PCs cannot
  read it. **Disconnect** in the same dialog deletes it; you can also revoke the key in the Console.
- Leave the server address at `https://api.anthropic.com` unless you go through a company proxy or gateway.
- Alternative: set `ANTHROPIC_API_KEY` before starting the tool. A key saved in the GUI takes precedence.
- The connector uses the official `anthropic` Python SDK with streaming. On models that support it
  (Opus 5.5, Sonnet 5.5, Fable 5.2, ...) a request Claude's safety filter declines is retried on a fallback model
  inside the same call (server-side fallback).

Server addresses and keys of the other connectors are saved the same way.

### Adding a model (the standard way)

1. **No code** - a server with the OpenAI chat API: add an entry to `backend/models.json`:

   ```json
   {"openai_compatible": [
     {"id": "my-vllm", "label": "My vLLM server", "base_url": "http://gpu-box:8000/v1",
      "api_key_env": "MY_VLLM_KEY", "models": ["qwen3.8-27b"]}
   ]}
   ```

2. **A few lines of Python** - anything else: put a file into `backend/app/providers/`. Every class that
   extends `AIProvider` is found automatically and appears in the model chooser.

   ```python
   from .base import AIProvider, GenerationRequest, ModelInfo

   class MyProvider(AIProvider):
       id = "my-model"
       label = "My model"

       def list_models(self):
           return [ModelInfo("my-model-v1", "My model v1")]

       def generate(self, request: GenerationRequest) -> str:
           # request.system = instructions, request.messages = [{"role": "user", "content": ...}]
           return my_client.chat(request.model, request.system, request.messages)
   ```

Restart the app after either change.

---

## 3. How to use it

The full guide is inside the app. In short:

1. **Choose project folder.** If it contains `.git`, the checkbox **Difference based (git commits)** becomes available.
2. **Fill the target list** with the **+** buttons (files, classes, functions) or through the search bar.
   - Source code based: all project files are listed; click a file to view it and its classes and functions.
     The checkbox **Select all source files** at the top of the list adds every source file except the project's
     own test files (untick it to remove them again). Test files are detected automatically and tagged **test** in
     the list. A file counts as a test when it is in a test folder (`test`, `tests`, `testing`, `unittest(s)`,
     `unit_tests`, ...), when its name says so (`test_foo.cpp`, `foo_test.cpp`, `foo-tests.cpp`, `foo.test.cpp`,
     `foo_unittest.cpp`, `FooTest.cpp`, `TestFoo.cpp`), or when it includes a test framework (GoogleTest, Catch2,
     doctest, Boost.Test, CppUTest, CppUnit, Qt Test, Unity, cmocka, Criterion). A test file can still be added
     by hand with its **+** button.
   - Difference based: choose a target commit and optionally an older base commit (default: the previous commit);
     the changed files are listed and shown side by side (base left, target right). The checkbox
     **Add all differences to the target list** adds every changed source file except test files.
3. Set the **pass rate goal** (empty = 100 %) and **coverage goal** (empty = 85 %), optionally type an
   **Additional request to the model** (for example "use parameterized tests"), choose a model, press
   **Generate test cases**. The request is sent with every prompt, the first version and each repair; the tool's
   fixed rules (one GoogleTest file, no `main()`) still apply.
4. On the **preview page** read and edit the tests, press **Run & take coverage** as often as you like,
   choose the output folder (default `tests/ai_generated` in the project) and press **Confirm**.
   Three sections stand side by side: **Target code** on the left (the target sources with per-line coverage),
   **Test code** (the editor) in the middle, and on the right the test cases with the **Tests**, **Coverage**,
   **Build** and **History** tabs. Clicking a test on the **Tests** tab jumps to the first line it covers and highlights its lines in a separate colour. The **History**
   tab shows the result and time of every round. **Hide summary** (top right) folds away the pass-rate, coverage and
   build cards and leaves their numbers in the banner, so the sections get taller.
5. Optionally press **Save result to database** to keep the run for later comparison (see
   [Results database](#results-database)).

Confirm writes the test files, a `CMakeLists.txt` that builds them, `TEST_REPORT.md` and `coverage_report.json`.

- **Moving between steps:** the step names at the top (**Project**, **Target list**, **Generate**, **Preview**)
  are buttons that jump to any step already reached. For example, go from the preview back to the target list and
  then return to **Preview** without generating again. **Generate** shows the progress and log of the last
  generation. A new generation can start only when the running one has finished.
- **Column widths:** on every page, drag the border between two columns (the pointer turns into a ↔ arrow). The
  column on one side grows by exactly what the column on the other side loses. This also works between the code and
  its outline, and between the base and target halves of the difference view. Double-click a border to restore the
  default widths. Widths are kept while you move between steps. Restarting the app or opening another project brings
  back the default widths.
- **Collapsing sections:** on the preview page each of the three sections has a collapse button (→|←) at the right end
  of its header. A collapsed section shrinks to a narrow strip with its name; the open sections share its room in their
  old proportions. Click the strip to open the section again at its old width. One section always stays open. A
  collapsed editor keeps your edits and undo history. Collapsed sections, like widths, are kept while you move between
  steps and reset on restart or with another project.

### How the generation works

1. The project is compiled once with `--coverage -O0` (files with `main()` and the project's own test files, detected
   as described above, are left out unless they are in the target list).
   In the difference based option the **target commit** is exported and built, not the working tree.
2. The model writes one test file per source unit (`foo.hpp` + `foo.cpp` -> `test_foo.cpp`).
3. Tests are built, linked with GoogleTest, run, and `gcov` is read. Then every test is run once more on its
   own (counters reset in between) to record which target lines it covers (up to 500 tests / 4 minutes).
4. Pass rate = passed tests / all tests. Coverage = covered lines / executable lines **of the target list only**
   (a header declaration counts its definition, a class counts its member functions).
5. If a goal is missed, compiler errors, failing tests and the text of the uncovered lines go back to the
   model. This repeats for up to 5 repair rounds (changeable in **Build settings**).
6. The preview opens when both goals are met. If they are still missed after the last repair round, the
   preview opens with the **current result and a notice** saying what is missing.

### Results database

**Save result to database** on the preview page stores the run as one row of the table `runs` in a SQLite file,
`%LOCALAPPDATA%\AIUnitTestGenerator\results.db` (change it with `AIUTG_RESULTS_DB`). The save dialog shows what
will be stored and takes an optional note. The result shown on the page is saved: after **Run & take coverage** it
includes your edits (`tests_edited_by_user` = `yes`), and edits that were not run are left out. Saving the same run
again updates its row; the button then reads **Saved as run #N**. Runs are only stored when you press the button.

Open the file with any SQLite tool, for example the free DB Browser for SQLite. To get a CSV file for Excel
(in Excel use **Data > From Text/CSV**), run this in PowerShell; it writes `results.csv` into the current folder:

```powershell
& "$env:LOCALAPPDATA\AIUnitTestGenerator\venv\Scripts\python.exe" -c "import sqlite3, csv, os; con = sqlite3.connect(os.path.expandvars(r'%LOCALAPPDATA%\AIUnitTestGenerator\results.db')); cur = con.execute('SELECT * FROM runs'); f = open('results.csv', 'w', newline='', encoding='utf-8-sig'); w = csv.writer(f); w.writerow([c[0] for c in cur.description]); w.writerows(cur); f.close()"
```

Lists are stored as JSON text, yes/no values as `yes`/`no`, times in seconds, rates in percent.

| Column | Meaning |
| --- | --- |
| `id`, `job_id` | row number (the "run #" in the GUI) and the run's internal id |
| `saved_at`, `started_at`, `finished_at` | when the result was saved, and when the generation started and ended (local time) |
| `tool_version`, `note` | version of this tool; the note typed in the save dialog |
| `project_name`, `project_path` | name and path of the project folder |
| `repo_name`, `repo_url`, `repo_branch`, `repo_commit` | git remote (`origin`) name and address (a user name or token in it is removed), branch and commit; empty without `.git` |
| `repo_uncommitted_changes` | `yes` when tracked files had uncommitted changes, so the tested code is not exactly `repo_commit` |
| `project_source_files`, `project_lines` | the project's C/C++ source and header files and their lines (all lines, blank and comment lines included) |
| `project_test_files`, `project_test_lines` | how many of those are the project's own test files, and their lines |
| `option`, `target_commit`, `base_commit` | `source` or `diff`, and the commits of the difference based option |
| `targets`, `target_count` | the target list (kind, name, file) and its length |
| `target_files`, `target_lines` | files and source lines the targets stand for: a header declaration brings in its definition, a class its member functions; a line counts once |
| `target_executable_lines` | target lines gcov counts as executable, the base of the coverage rate |
| `connector`, `model`, `temperature` | the AI connector and model, and the sampling temperature of the requests |
| `user_request_given`, `user_request` | whether an additional request was sent to the model (`yes`/`no`), and its text |
| `pass_goal`, `coverage_goal`, `max_repair_rounds` | the goals and the repair round limit |
| `compiler`, `cxx_std`, `build_settings`, `host` | compiler version, C++ standard, all build settings, and the operating system and processor |
| `total_seconds` | from **Generate test cases** to the end of the generation (runs of your edits not included) |
| `prepare_seconds` | analysing the targets and building the project before the first model request |
| `model_seconds`, `build_run_seconds` | waiting for the model, and building, running and measuring the tests, summed over all rounds |
| `rounds` | rounds in which the model wrote (round 1) or repaired the tests |
| `round_seconds` | time of each round, model plus build and run |
| `rounds_detail` | per round: model time, run time, build OK, tests, passed, pass rate, coverage |
| `stop_reason` | `goals met`, `repair rounds used up`, `the model returned the same tests again` or `nothing the model could be asked to repair` |
| `goals_met`, `pass_goal_met`, `coverage_goal_met`, `build_ok` | `yes`/`no` for the saved result |
| `test_files`, `test_code_lines` | the generated test files and their lines |
| `tests_total`, `tests_passed`, `tests_failed` | test cases of the saved result |
| `pass_rate`, `fail_rate` | percent of the tests that passed and failed |
| `line_coverage`, `covered_lines` | gcov line coverage of the targets in percent, and the covered lines |
| `failed_tests` | names of the failed tests (`Suite.Test`) |
| `test_program_crashed` | `yes` when the test program crashed or hung and every test was run on its own |
| `possible_bugs_flagged` | `// POSSIBLE BUG:` comments: places where the model thought the code under test looks wrong |
| `first_build_ok`, `first_pass_rate`, `first_line_coverage` | result of the model's first version, before any repair |
| `tests_edited_by_user`, `manual_runs` | `yes` when the saved result comes from your edited tests, and how often you pressed **Run & take coverage** |

---

## 4. Project layout

```
run.bat                      Windows start: Python environment + window (double-click)
run.py                       the desktop window (pywebview) and its JavaScript bridge
requirements.txt             Python packages
backend/
  model_catalog.json         the ten shipped open-source models
  models.json                extra OpenAI-compatible endpoints (no code)
  app/
    main.py                  collects the API routes (called in-process by run.py)
    config.py                settings (environment variables)
    api/                     API routes: project.py, git.py, models.py, jobs.py
    core/
      process.py             child-process options (no console windows on Windows)
      cpp_parser.py          classes/functions of C/C++ files (tree-sitter)
      project.py             files on disk or at a commit, search
      git_service.py         branches, commits, differences, side-by-side rows, repository facts
      targets.py             target list -> source line regions, test file groups
      gtest_setup.py         finds or builds GoogleTest
      test_runner.py         build, run, gcov coverage over the targets
      prompts.py             instructions sent to the model
      generator.py           the generate / run / repair job, re-run, confirm
      results_db.py          the results database (SQLite) behind "Save result to database"
    providers/               AI connectors (base.py = the standard interface)
  tests/                     automated backend tests + fake AI server
frontend/
  src/                       React + TypeScript GUI (components/ = panels and pages)
  dist/                      built GUI loaded by the desktop window
scripts/create_sample_project.py   demo project with git history
```

Every source file starts with a header that states its name and purpose.

### Developing

```bat
pip install -r requirements-dev.txt
python -m pytest backend\tests          :: backend tests (need g++, gcov, git)

cd frontend && npm install
npm run build                           :: rebuild frontend\dist (the window loads it)
npm run dev                             :: GUI with hot reload on :5173, then in another terminal:
python run.py --dev http://localhost:5173 --debug
```

---

## 5. Limits and notes

- **Compilers:** GCC 9+ with its `gcov`. Clang/`llvm-cov gcov` is not supported for coverage.
  On Windows the tool puts the compiler's folder (e.g. `C:\msys64\ucrt64\bin`) first on `PATH` for its builds
  and test runs. Other MinGW folders on `PATH` (Git Bash adds `C:\Program Files\Git\mingw64\bin`) have their own copies
  of the compiler's runtime DLLs, and loading those makes the link fail with `ld returned 116 exit status`.
  If you compile by hand from Git Bash, you can hit the same error.
- **Coverage type:** line coverage. Branch coverage is not reported.
- **Building your project:** the tool compiles the sources itself (it does not run your CMake/Bazel build).
  Every folder with headers is put on the include path. Projects that need generated code, special defines or
  external libraries need those added under **Build settings** (include folders, flags, excluded files).
  A source file that does not compile is left out and reported on the preview page under **Build**.
- **What tests can reach:** tests use the public interface in the headers. File-local (`static`) functions are
  covered indirectly.
- **Test quality depends on the model.** Passing tests and high coverage do not prove the assertions are
  meaningful; review them on the preview page. The offline demo writes smoke tests only.
- **Verification status:** the build/run/coverage engine, both options, the GUI and the repair loop are
  covered by automated tests. The Ollama, OpenAI-compatible and Anthropic connectors are tested against a
  local fake server. The Ollama connector was also run against a real Ollama 0.40 with `qwen2.5-coder:7b`
  (December 2026); the OpenAI-compatible and Anthropic connectors were not tested against the real services.
  The backend tests pass on Windows (MSYS2 GCC 14) and in WSL Ubuntu.
- **Platform:** the desktop app targets Windows. `run.py` uses pywebview, which can also open a window on
  Linux or macOS if that system's web view libraries are installed, but that was not tested.
- **Security:** the tool compiles and runs generated code (the model's tests) on your PC. Review what you
  run, especially with models you do not trust.
