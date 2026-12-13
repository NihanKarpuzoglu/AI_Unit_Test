<!--
  File:    CLAUDE.md
  Project: AI Unit Test Generator
  Purpose: Instructions for Claude Code when working in this project.
           Area-specific notes are in backend/CLAUDE.md and frontend/CLAUDE.md.
-->

# AI Unit Test Generator

A Windows desktop app that has an AI model write GoogleTest tests for C/C++ code, then builds them, runs them,
measures gcov line coverage, and has the model repair the tests until the pass-rate and coverage goals are met.
User-facing documentation is in [README.md](README.md). Read it when a task touches installation, connectors or the generation workflow.

## Architecture (the one thing to get right)

- `run.py` opens a **pywebview** window (Edge WebView2) that shows the built GUI from `frontend/dist`.
- **There is no HTTP server.** The GUI calls `window.pywebview.api.request(method, url, body)`. `run.py`'s
  `Bridge` hands that to an in-process FastAPI `TestClient(create_app())`. The FastAPI routes in
  `backend/app/api/` are the API, but they are only reached through that bridge. Don't add CORS, ports,
  uvicorn or `fetch()` calls.
- Flow: `frontend/src/api.ts` → bridge → `backend/app/api/*.py` (routes) → `backend/app/core/*.py` (engine)
  → `backend/app/providers/*.py` (AI connectors).
- Runtime data (job folders, GoogleTest cache, saved settings, `error.log`) lives in `config.DATA_DIR`
  (`%LOCALAPPDATA%\AIUnitTestGenerator`, or `~/.aiutg` outside Windows), never in the repo.

## Commands

Run these from this folder (`ai-unit-test-generator/`). The git repository root is the parent folder `ai-unit-test/`.

```bash
pip install -r requirements-dev.txt
python -m pytest backend/tests                 # needs g++, gcov and git on PATH; slow (real builds)
python -m pytest backend/tests -k parser       # a single test by name
python scripts/create_sample_project.py sample_project   # demo C/C++ project with 4 commits (git-ignored)

cd frontend && npm install && npm run build    # type-check (tsc) and rebuild frontend/dist
cd frontend && npm run dev                     # Vite on :5173, then: python run.py --dev http://localhost:5173 --debug
python run.py --debug                          # start the app with dev tools (F12)
```

**Don't run `g++` by hand from Git Bash.** Git Bash puts `C:\Program Files\Git\mingw64\bin` first on PATH. Its
`libstdc++-6.dll`/`libwinpthread-1.dll` get loaded into MSYS2's linker, which then dies with no message
(`collect2.exe: error: ld returned 116 exit status`). The app and the tests avoid this, because
`test_runner._add_compiler_to_path()` moves the compiler's folder to the front of PATH. Keep that behaviour
when changing how child programs are started. For manual compiles, use PowerShell/cmd or put
`/c/Program Files/msys64/ucrt64/bin` first on PATH.
The app's own venv (`%LOCALAPPDATA%\AIUnitTestGenerator\venv\Scripts\python.exe`) already has pytest.

There is no linter or formatter config. Follow the style of the surrounding code (the code has `# noqa:` markers for ruff/flake8).

## Conventions (apply to every file)

- **File header:** every source file starts with a header giving `File:` (path relative to this folder),
  `Project: AI Unit Test Generator` and `Purpose:`. That covers Python docstrings, `/* */` in TS/CSS,
  `rem` in .bat, `#` in requirements/.gitignore, `_file`/`_project`/`_purpose` keys in JSON, and
  `description` in package.json. Add the header to new files and update `Purpose:` when a file's role changes.
- Comments explain *why* in plain English. Some reference numbered requirements (`requirement 17`) from the
  original spec. Keep those references.
- Python ≥ 3.10 (the app's venv is 3.10). Every module uses `from __future__ import annotations`.
- Windows first: paths may be UNC (`\\wsl.localhost\...`). Use `pathlib` and don't assume POSIX.
- **Keep README.md up to date.** In the same change as the code, update the README section that describes what you changed:

  | You change | Update in README.md |
  | --- | --- |
  | prerequisites, `run.bat`, `run.py` options, start-up | §1 "Install and start" |
  | an env variable or default in `config.py` / `settings_store.py` | §1 "Settings" table |
  | `model_catalog.json`, `models.json`, a connector in `providers/` | §2 "AI models" |
  | GUI workflow, goals, repair loop, output files | §3 "How to use it" and `frontend/src/components/UserGuide.tsx` |
  | files or folders added, removed or renamed | §4 "Project layout" tree |
  | dev commands, `requirements*.txt`, frontend build | §4 "Developing" |
  | supported compilers/platforms, known limits, test status | §5 "Limits and notes" |

  Purely internal refactors that change none of these need no README edit. At the end of a task, say whether
  README.md was updated or why it didn't need to be.
- Pinned upper bounds in `requirements*.txt` (`fastapi<0.163`, `pytest<9`, `anthropic<3`) exist for known
  breakages explained in the comments. Don't lift them without testing.
- Changing `requirements.txt` makes `run.bat` reinstall packages on the next start (it compares the file byte-for-byte).
