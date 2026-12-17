<!--
  File:    backend/CLAUDE.md
  Project: AI Unit Test Generator
  Purpose: Instructions for Claude Code when working on the Python engine.
-->

# Backend (Python engine)

`backend/` is put on `sys.path` by `run.py` and the tests, so imports are `from app import ...` / `from app.core import ...`.

## Layout

- `app/main.py`: `create_app()` registers the routers from `app/api/` plus `/api/health`.
- `app/api/*.py`: thin routes (pydantic request models). Wrap calls to the engine in `with errors():` from
  `app/api/__init__.py`. It maps `KeyError` to 404, `PathError`/`GitError`/`ProviderError`/`ValueError`/`OSError`
  to 400 and `PermissionError` to 403. The GUI shows the `detail` text to the user, so make messages readable.
- `app/core/`: the engine. `generator.py` runs the generate → build → run → gcov → repair job.
  `test_runner.py` builds, runs and measures coverage. `targets.py` maps targets to line regions and test-file
  groups. `cpp_parser.py` uses tree-sitter. `git_service.py` and `project.py` read sources from disk or from a
  commit. `prompts.py` holds the model instructions.
- `app/config.py`: all settings and defaults, each overridable by an `AIUTG_*` env variable. Put new settings
  here and document them in README.md "Settings".
- `app/settings_store.py`: connector keys and addresses saved from the GUI (DPAPI-encrypted on Windows). Never log or return keys.

## Rules

- **Child processes** (g++, gcc, gcov, git, test binaries): always pass `**NO_WINDOW` from `app/core/process.py`
  and a `timeout`. The app runs under `pythonw`, so a missing flag flashes a console window on Windows.
- Git calls go through `git_service._git()` (it adds `-c safe.directory=*` and `core.quotepath=off`).
- Generation jobs run on background threads. Results are released only after the job finishes
  (`job.status`/`job.busy`, `job.snapshot()`), and the GUI polls `/api/jobs/...`.
- Results must come from tests that really ran. Never report pass rate or coverage that wasn't measured.
- Coverage is GCC/gcov line coverage over **the target list only**. Clang/llvm-cov is not supported.
- **Test file detection has one home:** `is_test_path()` / `is_test_text()` in `app/core/project.py`. The file tree
  (`"test": true`, used by "Select all source files"), the diff file list and the project build in
  `test_runner._project_sources` all use it. Extend the rules there, not in a copy, and add cases to
  `test_project_test_files_are_recognised`.

- **Results database** (`app/core/results_db.py`): one row per run the user saves with "Save result to database",
  SQLite file `config.RESULTS_DB`. To add a field, append it to `COLUMNS` (an existing file gets the column through
  `ALTER TABLE` on the next save), fill it in `record_for()` and add it to the README "Results database" table.
  Never rename or drop a column: users' files already hold data. Round times come from the history entries
  (`model_seconds`, `run_seconds`) and `job.unrun_round`, so keep those when changing the generation loop.
  Tests must point `config.RESULTS_DB` at a temp file (monkeypatch), never at the user's real database.

## AI connectors (`app/providers/`)

- Every non-abstract `AIProvider` subclass with an `id`, in any module of this folder, is registered
  automatically. Implement `list_models()` and `generate(request) -> str`. Raise `ProviderError` with a
  user-readable message. Override `verify()` if the key can be checked cheaply.
- OpenAI-compatible endpoints need no code: add them to `backend/models.json`.
- The ten shipped open models are listed in `backend/model_catalog.json`. If you change that list, update the
  README table and `test_open_model_catalog_has_ten_models`.
- `anthropic_provider.py` uses the official `anthropic` SDK with streaming. Keep `_FALLBACK_MODELS` and
  `_SERVER_FALLBACK_MODELS` in step with current Claude model IDs.

## Tests (`tests/`)

- `python -m pytest backend/tests` from the project folder. They build real C/C++ code (need g++, gcov, git)
  from the sample project made by `scripts/create_sample_project.py`.
- Connectors are tested against `tests/fake_ai_server.py` (it imitates Ollama, OpenAI and Anthropic, on port 18765).
  Its first reply is broken on purpose so the repair loop gets exercised. Never call real AI services in tests.
- The test module points `AIUTG_SETTINGS_FILE` at a temp file so the user's saved keys are never touched. Keep
  that line above the `app` imports.
- A new connector gets an entry in the `test_repair_loop_through_each_connector` parametrization, plus support in
  the fake server.
