"""
File:    backend/app/core/generator.py
Project: AI Unit Test Generator
Purpose: The generation job. It asks the chosen AI model to write tests for
         the target list, builds and runs them, measures pass rate and gcov
         coverage, and sends the problems back to the model for repair until
         the goals are met or the repair rounds are used up. Results are
         only released when the job has finished (requirements 50, 51).
         It also re-runs user-edited tests and saves the confirmed files.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path, PurePosixPath

from .. import config, providers
from ..providers import GenerationRequest, ProviderError
from . import git_service, prompts
from .project import SourceView, resolve_path
from .targets import ResolvedTarget, Target, group_into_test_files, resolve
from .test_runner import BuildSettings, Workspace

_MAX_CONTEXT_CHARS = 120_000
MAX_USER_REQUEST = 4000
_HEADER_EXT = (".h", ".hpp", ".hh", ".hxx")


class Cancelled(Exception):
    """Raised inside the worker when the user pressed Cancel."""


class Job:
    """State of one generation run, polled by the GUI."""

    def __init__(self, params: dict) -> None:
        self.id = uuid.uuid4().hex[:12]
        self.params = params
        self.status = "running"          # running | done | error | cancelled
        self.busy = False                # True while a re-run is in progress
        self.phase = "Starting"
        self.round = 0
        self.max_rounds = int(params["max_rounds"])
        self.log: list[dict] = []
        self.history: list[dict] = []
        self.error = ""
        self.files: dict[str, str] = {}
        self.result: dict | None = None
        self.goals_met = False
        self.info = ""
        self.created = time.time()
        self.finished = 0.0              # when the generation (not a later manual run) ended
        self.prepare_seconds = 0.0       # analysis and project build before the first model call
        self.stop_reason = ""
        # A last repair round whose tests were not run (the model returned the
        # same tests); it has no history entry but its model time counts.
        self.unrun_round: dict | None = None
        self.recorded_id: int | None = None   # row in the results database, once saved
        self.dir = config.JOBS_DIR / self.id
        self.source_root: Path | None = None
        self.resolved: list[ResolvedTarget] = []
        self.workspace: Workspace | None = None
        self.contexts: dict[str, dict] = {}
        self._cancel = threading.Event()
        self._lock = threading.Lock()

    # -- helpers ---------------------------------------------------------
    def say(self, message: str, level: str = "info") -> None:
        with self._lock:
            self.log.append({"t": round(time.time() - self.created, 1), "level": level, "msg": message})

    def set_phase(self, phase: str) -> None:
        self.phase = phase
        self.say(phase, "phase")

    def check(self) -> None:
        if self._cancel.is_set():
            raise Cancelled()

    def cancel(self) -> None:
        self._cancel.set()

    def goals(self, result: dict) -> dict:
        p = self.params
        build_ok = result["build"]["ok"]
        pass_met = build_ok and result["tests"]["total"] > 0 and result["tests"]["pass_rate"] >= p["pass_goal"]
        cov_met = build_ok and result["coverage"]["total"] > 0 and \
            result["coverage"]["percent"] >= p["coverage_goal"]
        return {"pass_goal": p["pass_goal"], "coverage_goal": p["coverage_goal"],
                "pass_met": bool(pass_met), "coverage_met": bool(cov_met), "met": bool(pass_met and cov_met)}

    def snapshot(self, since: int = 0) -> dict:
        """What the GUI may see. Tests and results only once finished."""
        with self._lock:
            data = {"id": self.id, "status": self.status, "busy": self.busy, "phase": self.phase,
                    "round": self.round, "max_rounds": self.max_rounds, "log": self.log[since:],
                    "log_size": len(self.log), "history": self.history, "error": self.error,
                    "mode": self.params["mode"], "project_root": self.params["project_root"],
                    "default_output_dir": self.params["default_output_dir"],
                    "provider": self.params["provider"], "model": self.params["model"],
                    "user_request": self.params["user_request"], "recorded_id": self.recorded_id}
        if self.status == "done" and self.result is not None:
            data.update(files=self.files, result=self.result, goals=self.goals(self.result),
                        goals_met=self.goals_met, info=self.info)
        return data


class JobManager:
    def __init__(self) -> None:
        self.jobs: dict[str, Job] = {}

    def get(self, job_id: str) -> Job:
        if job_id not in self.jobs:
            raise KeyError(job_id)
        return self.jobs[job_id]

    def start(self, body: dict) -> Job:
        root = resolve_path(Path(body.get("project_root", "")))
        if not root.is_dir():
            raise ValueError("Project folder not found")
        targets = [Target.from_dict(t) for t in body.get("targets", [])]
        if not targets:
            raise ValueError("The target list is empty")
        mode = "diff" if body.get("mode") == "diff" else "source"

        def goal(value, default: float) -> float:
            # Requirements 15 and 16: empty input falls back to the default goal.
            try:
                return max(0.0, min(100.0, float(value)))
            except (TypeError, ValueError):
                return default

        params = {
            "project_root": str(root), "mode": mode, "targets": targets,
            "target_commit": body.get("target_commit") or "", "base_commit": body.get("base_commit") or "",
            "pass_goal": goal(body.get("pass_goal"), config.DEFAULT_PASS_GOAL),
            "coverage_goal": goal(body.get("coverage_goal"), config.DEFAULT_COVERAGE_GOAL),
            "provider": body.get("provider") or "demo", "model": body.get("model") or "",
            "max_rounds": max(0, min(20, int(body.get("max_rounds", config.DEFAULT_MAX_ROUNDS)))),
            "settings": BuildSettings.from_dict(body.get("settings")),
            "default_output_dir": str(root / config.DEFAULT_TEST_SUBDIR),
            # Optional extra instructions typed by the user; sent with every prompt.
            "user_request": str(body.get("user_request") or "").strip()[:MAX_USER_REQUEST],
        }
        if mode == "diff":
            if not git_service.is_repo(root):
                raise ValueError("The difference based option needs a .git folder in the project")
            if not params["target_commit"]:
                raise ValueError("Choose a target commit")
            params["target_commit"] = git_service.resolve(str(root), params["target_commit"])
        provider = providers.get(params["provider"])
        if not params["model"]:
            models = provider.list_models()
            if not models:
                raise ValueError("No model is available for the chosen connector")
            params["model"] = models[0].id
        job = Job(params)
        self.jobs[job.id] = job
        threading.Thread(target=_run_job, args=(job,), daemon=True).start()
        return job

    def rerun(self, job: Job, files: dict[str, str]) -> None:
        """Requirement 54: run the (edited) tests again and take coverage."""
        if job.status != "done" or job.workspace is None:
            raise ValueError("The job has no finished result yet")
        if job.busy:
            raise ValueError("A run is already in progress")
        clean = _clean_files(files)
        if not clean:
            raise ValueError("There are no test files to run")
        job.busy = True
        job.set_phase("Running edited tests")

        def work() -> None:
            try:
                result = job.workspace.run(clean, job.say)
                job.files = clean
                job.result = result
                job.goals_met = job.goals(result)["met"]
                job.info = "" if job.goals_met else _goal_message(job, result, manual=True)
                job.history.append(_history_entry(len(job.history) + 1, result, "manual run"))
                job.say("Run finished", "phase")
            except Exception as exc:  # noqa: BLE001
                job.say(f"Run failed: {exc}", "error")
            finally:
                job.busy = False

        threading.Thread(target=work, daemon=True).start()

    def confirm(self, job: Job, output_dir: str, files: dict[str, str], overwrite: bool) -> dict:
        """Requirements 57-60: save tests and all test related files."""
        if job.status != "done":
            raise ValueError("The job has no finished result yet")
        clean = _clean_files(files) or job.files
        root = Path(job.params["project_root"])
        out = Path(output_dir.strip()) if output_dir and output_dir.strip() else Path(job.params["default_output_dir"])
        if not out.is_absolute():
            out = root / out
        out = resolve_path(out)
        extra = _support_files(job, clean, out)
        everything = {**clean, **extra}
        existing = [n for n in everything if (out / n).exists()]
        if existing and not overwrite:
            return {"saved": False, "conflicts": existing, "output_dir": str(out)}
        out.mkdir(parents=True, exist_ok=True)
        for name, content in everything.items():
            (out / name).write_text(content, encoding="utf-8")
        job.files = clean
        return {"saved": True, "output_dir": str(out), "files": sorted(everything)}


manager = JobManager()


def _clean_files(files: dict[str, str] | None) -> dict[str, str]:
    clean: dict[str, str] = {}
    for name, content in (files or {}).items():
        base = PurePosixPath(str(name).replace("\\", "/")).name
        if base and base.lower().endswith((".cpp", ".cc", ".cxx")) and isinstance(content, str):
            clean[base] = content
    return clean


def _history_entry(n: int, result: dict, label: str, model_seconds: float = 0.0) -> dict:
    """One row of the History tab. ``model_seconds`` is the time the model took
    to write or repair the tests, ``run_seconds`` the time to build, run and
    measure them."""
    return {"round": n, "label": label, "build_ok": result["build"]["ok"],
            "tests": result["tests"]["total"], "passed": result["tests"]["passed"],
            "pass_rate": result["tests"]["pass_rate"], "coverage": result["coverage"]["percent"],
            "model_seconds": round(model_seconds, 1), "run_seconds": result.get("duration", 0.0)}


def _goal_message(job: Job, result: dict, manual: bool = False) -> str:
    g = job.goals(result)
    parts = []
    if not result["build"]["ok"]:
        parts.append("some test files do not build")
    if not g["pass_met"]:
        parts.append(f"pass rate is {result['tests']['pass_rate']:g}% (goal {g['pass_goal']:g}%)")
    if not g["coverage_met"]:
        if result["coverage"]["total"] == 0 and result["build"]["ok"]:
            parts.append("no executable lines of the targets were found in the build")
        else:
            parts.append(f"coverage is {result['coverage']['percent']:g}% (goal {g['coverage_goal']:g}%)")
    what = "; ".join(parts)
    if manual:
        return what[:1].upper() + what[1:] + "."
    return (f"The goals were not reached after {job.round - 1} repair round(s): {what}. "
            "This is the current result. You can edit the tests below and press "
            "\"Run & take coverage\", or go back and generate again.")


# ----------------------------------------------------------------------
def _run_job(job: Job) -> None:
    try:
        _generate(job)
        job.finished = time.time()
        job.status = "done"
        job.set_phase("Finished")
    except Cancelled:
        job.status = "cancelled"
        job.say("Cancelled by the user", "phase")
    except (ProviderError, git_service.GitError, RuntimeError, ValueError, OSError) as exc:
        job.status = "error"
        job.error = str(exc)
        job.say(str(exc), "error")
    except Exception as exc:  # noqa: BLE001 - never leave a job hanging
        job.status = "error"
        job.error = f"Unexpected error: {exc!r}"
        job.say(job.error, "error")


def _generate(job: Job) -> None:
    p = job.params
    root = Path(p["project_root"])
    settings: BuildSettings = p["settings"]
    job.dir.mkdir(parents=True, exist_ok=True)

    # 1. Decide which source tree is built and tested.
    if p["mode"] == "diff":
        job.set_phase("Exporting the target commit")
        source_root = job.dir / "src"
        git_service.export(str(root), p["target_commit"], source_root)
    else:
        source_root = root
    view = SourceView(source_root)
    job.source_root = source_root
    job.check()

    # 2. Resolve the target list to line regions and group it into test files.
    job.set_phase("Analysing the target list")
    resolved = resolve(view, p["targets"])
    job.resolved = resolved
    groups = group_into_test_files(resolved)
    job.say(f"{len(p['targets'])} target(s) -> {len(groups)} test file(s): " + ", ".join(groups))

    # 3. Build the project once with gcov instrumentation.
    job.set_phase("Building the project with gcov instrumentation")
    ws = Workspace(job.dir, source_root, resolved, settings)
    ws.prepare(job.say)
    job.workspace = ws
    job.check()

    provider = providers.get(p["provider"])
    for name, items in groups.items():
        job.contexts[name] = _context(job, view, ws, name, items)

    def ask(name: str, task: str, feedback: dict | None = None, previous: str = "") -> str:
        ctx = dict(job.contexts[name], task=task, round=job.round)
        if task == "repair":
            ctx.update(feedback=feedback or {}, previous_code=previous)
            prompt = prompts.repair_prompt(ctx)
        else:
            prompt = prompts.generation_prompt(ctx)
        request = GenerationRequest(model=p["model"], system=prompts.SYSTEM,
                                    messages=[{"role": "user", "content": prompt}], context=ctx)
        reply = provider.generate(request)
        code = prompts.extract_code(reply)
        if "TEST" not in code:
            raise ProviderError(f"The model did not return a test file for {name}. "
                                f"Reply started with: {reply[:200]!r}")
        return code

    def ask_all(names: list[str], task: str, feedback: dict[str, dict] | None = None) -> float:
        """Ask for all test files; return the seconds the model took."""
        started = time.time()
        with ThreadPoolExecutor(max_workers=min(4, len(names))) as pool:
            futures = {n: pool.submit(ask, n, task, (feedback or {}).get(n), job.files.get(n, ""))
                       for n in names}
            for n, fut in futures.items():
                job.files[n] = fut.result()
                job.say(f"  {n}: {'written' if task == 'generate' else 'revised'} "
                        f"({job.files[n].count('TEST')} tests)")
                job.check()
        return time.time() - started

    # 4. First generation.
    job.round = 1
    job.prepare_seconds = round(time.time() - job.created, 1)
    job.set_phase(f"Asking {provider.label} ({p['model']}) to write the tests")
    model_seconds = ask_all(list(groups), "generate")

    # 5. Run, check goals, repair. Repeat.
    while True:
        job.check()
        job.set_phase(f"Round {job.round}: building and running the tests")
        result = ws.run(job.files, job.say)
        goals = job.goals(result)
        label = "first version" if job.round == 1 else f"repair {job.round - 1}"
        job.history.append(_history_entry(job.round, result, label, model_seconds))
        job.say(f"Round {job.round}: {result['tests']['passed']}/{result['tests']['total']} tests pass "
                f"({result['tests']['pass_rate']:g}%), target coverage {result['coverage']['percent']:g}%"
                + ("" if result["build"]["ok"] else ", build errors"))
        job.result = result
        if goals["met"]:
            job.goals_met = True
            job.info = ""
            job.stop_reason = "goals met"
            job.say("Goals are met", "phase")
            return
        if job.round > job.max_rounds:
            job.goals_met = False
            job.info = _goal_message(job, result)
            job.stop_reason = "repair rounds used up"
            job.say("Repair rounds used up - showing the current result", "phase")
            return

        feedback = _feedback(job, view, groups, result)
        if not feedback:
            job.goals_met = False
            job.info = _goal_message(job, result)
            job.stop_reason = "nothing the model could be asked to repair"
            return
        before = dict(job.files)
        job.round += 1
        job.set_phase(f"Round {job.round}: asking the model to repair {len(feedback)} test file(s)")
        model_seconds = ask_all(list(feedback), "repair", feedback)
        if job.files == before:
            job.say("The model returned the same tests again - stopping early")
            job.goals_met = False
            job.info = _goal_message(job, result)
            job.stop_reason = "the model returned the same tests again"
            job.unrun_round = {"round": job.round, "label": f"repair {job.round - 1}",
                               "model_seconds": round(model_seconds, 1), "run_seconds": 0.0,
                               "note": "same tests as the round before, not run again"}
            return


# ----------------------------------------------------------------------
def _context(job: Job, view: SourceView, ws: Workspace, test_file: str, items: list[ResolvedTarget]) -> dict:
    """Everything the model needs to know for one test file."""
    files: list[str] = []
    for r in items:
        for f in [r.target.file, *r.files()]:
            if f not in files:
                files.append(f)
    all_files = view.files()
    by_stem: dict[str, list[str]] = {}
    for f in view.source_files():
        by_stem.setdefault(PurePosixPath(f).stem, []).append(f)
    for f in list(files):  # sibling header/source with the same name
        for sib in by_stem.get(PurePosixPath(f).stem, []):
            if sib not in files:
                files.append(sib)

    sources: dict[str, str] = {}
    total = 0
    for f in files:
        text = view.read(f)
        if text is None:
            continue
        sources[f] = text
        total += len(text)
    # First-level project headers included by those files give the model the
    # types it needs (kept within a size budget).
    include_dirs = ws.include_dirs()
    known = set(all_files)
    for f in list(sources):
        for inc in _includes(sources[f]):
            for cand in [str(PurePosixPath(f).parent / inc), inc, *[f"{d}/{inc}" for d in include_dirs]]:
                cand = os.path.normpath(cand).replace("\\", "/")
                if cand in known and cand not in sources:
                    text = view.read(cand)
                    if text is not None and total + len(text) <= _MAX_CONTEXT_CHARS:
                        sources[cand] = text
                        total += len(text)
                    break
    if total > _MAX_CONTEXT_CHARS:
        job.say(f"  note: sources for {test_file} are large ({total} characters)", "warn")

    headers = [f for f in sources if f.lower().endswith(_HEADER_EXT)]
    c_headers = [h for h in headers if h.lower().endswith(".h") and 'extern "C"' not in sources[h]
                 and any(s.lower().endswith(".c") for s in by_stem.get(PurePosixPath(h).stem, []))]
    stem = PurePosixPath(test_file).stem.replace("test_", "", 1)
    return {
        "test_file": test_file,
        "suite_prefix": "".join(part.capitalize() for part in stem.split("_")) or "Unit",
        "targets": [r.target.to_dict() for r in items],
        "regions": {r.target.label: r.regions for r in items},
        "sources": sources, "headers": headers, "c_headers": c_headers,
        "cxx_std": job.params["settings"].cxx_std,
        "pass_goal": job.params["pass_goal"], "coverage_goal": job.params["coverage_goal"],
        "user_request": job.params["user_request"],
    }


def _includes(text: str) -> list[str]:
    import re
    return re.findall(r'^\s*#\s*include\s*"([^"]+)"', text, re.M)


def _feedback(job: Job, view: SourceView, groups: dict[str, list[ResolvedTarget]], result: dict) -> dict:
    """Problems per test file, used as the repair prompt."""
    feedback: dict[str, dict] = {}
    build = result["build"]
    coverage_goal = job.params["coverage_goal"]
    cov_by_label = {t["label"]: t for t in result["coverage"]["targets"]}
    single = len(groups) == 1
    for name, items in groups.items():
        fb: dict = {}
        if name in build["file_errors"]:
            fb["compile_errors"] = build["file_errors"][name]
        if build["link_error"]:
            fb["link_error"] = build["link_error"]
        failed = [c for c in result["tests"]["cases"]
                  if c["status"] == "failed" and (c["file"] == name or (not c["file"] and single))]
        if failed:
            fb["failed_tests"] = failed
        if not fb.get("compile_errors") and not build["link_error"]:
            uncovered = []
            covered = total = 0
            for r in items:
                t = cov_by_label.get(r.target.label)
                if not t:
                    continue
                covered += t["covered"]
                total += t["total"]
                for u in t["uncovered"]:
                    text = (view.read(u["file"]) or "").splitlines()
                    lines = [(n, text[n - 1] if 0 < n <= len(text) else "") for n in u["lines"]]
                    uncovered.append({"file": u["file"], "lines": lines})
            percent = round(100.0 * covered / total, 2) if total else 0.0
            if total and percent < coverage_goal and uncovered:
                fb["uncovered"] = uncovered
                fb["coverage"] = percent
        if fb:
            feedback[name] = fb
    return feedback


def _support_files(job: Job, files: dict[str, str], out: Path) -> dict[str, str]:
    """CMake project and reports saved next to the confirmed tests."""
    root = Path(job.params["project_root"])
    ws = job.workspace
    rel_root = os.path.relpath(root, out).replace("\\", "/")
    sources = []
    if ws is not None:
        built = {p.name for p in ws.proj_objects}
        for i, rel in enumerate(ws._project_sources()):  # noqa: SLF001 - same list as the build
            if f"{i:04d}_{Path(rel).stem}.o" in built:
                sources.append(rel)
    includes = ws.include_dirs() if ws is not None else ["."]
    settings: BuildSettings = job.params["settings"]
    std = "".join(ch for ch in settings.cxx_std if ch.isdigit()) or "17"
    cmake = f"""# ------------------------------------------------------------------
# File:    CMakeLists.txt
# Purpose: Builds and runs the unit tests in this folder with GoogleTest
#          and gcov coverage. Written by the AI Unit Test Generator.
#
# Usage:   cmake -S . -B build && cmake --build build
#          ctest --test-dir build --output-on-failure
#          (coverage: run the tests, then use gcov on build/**/*.gcda)
# ------------------------------------------------------------------
cmake_minimum_required(VERSION 3.14)
project(ai_generated_unit_tests C CXX)

set(CMAKE_CXX_STANDARD {std})
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(PROJECT_ROOT "${{CMAKE_CURRENT_SOURCE_DIR}}/{rel_root}")
option(ENABLE_COVERAGE "Instrument the code for gcov" ON)

find_package(GTest QUIET)
if(NOT GTest_FOUND)
  include(FetchContent)
  FetchContent_Declare(googletest
    URL {config.GTEST_URL})
  set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
  FetchContent_MakeAvailable(googletest)
endif()

add_library(code_under_test STATIC
{os.linesep.join(f'  "${{PROJECT_ROOT}}/{s}"' for s in sources) or '  # (no project sources)'}
)
target_include_directories(code_under_test PUBLIC
{os.linesep.join(f'  "${{PROJECT_ROOT}}/{d}"' for d in includes if not Path(d).is_absolute())}
)

add_executable(unit_tests
{os.linesep.join(f'  {n}' for n in sorted(files))}
)
target_link_libraries(unit_tests PRIVATE code_under_test GTest::gmock GTest::gtest_main)

if(ENABLE_COVERAGE AND CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
  target_compile_options(code_under_test PRIVATE --coverage -O0 -g)
  target_compile_options(unit_tests PRIVATE --coverage -O0 -g)
  target_link_options(unit_tests PRIVATE --coverage)
endif()

enable_testing()
include(GoogleTest)
gtest_discover_tests(unit_tests)
"""
    result = job.result or {}
    goals = job.goals(result) if result else {}
    tests = result.get("tests", {})
    cov = result.get("coverage", {})
    lines = [
        "# Unit test report", "",
        "Written by the AI Unit Test Generator.", "",
        f"- Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"- Project: `{root}`",
        f"- Option: {'difference based' if job.params['mode'] == 'diff' else 'source code based'}",
    ]
    if job.params["mode"] == "diff":
        lines.append(f"- Target commit: `{job.params['target_commit'][:12]}`"
                     + (f", base commit: `{job.params['base_commit'][:12]}`" if job.params["base_commit"]
                        else ", base: previous commit"))
    lines += [
        f"- AI model: {job.params['provider']} / {job.params['model']}",
        f"- Goals: pass rate {goals.get('pass_goal', 0):g}%, coverage {goals.get('coverage_goal', 0):g}%"
        f" -> {'met' if goals.get('met') else 'NOT met'}",
        f"- Tests: {tests.get('passed', 0)} of {tests.get('total', 0)} pass ({tests.get('pass_rate', 0):g}%)",
        f"- Line coverage of the targets (gcov): {cov.get('percent', 0):g}% "
        f"({cov.get('covered', 0)} of {cov.get('total', 0)} lines)", "",
        "## Targets", "", "| Target | Kind | Coverage | Lines |", "| --- | --- | --- | --- |",
    ]
    for t in cov.get("targets", []):
        lines.append(f"| `{t['label']}` | {t['kind']} | {t['percent']:g}% | {t['covered']}/{t['total']} |")
    lines += ["", "## Test cases", "", "| Test | File | Result |", "| --- | --- | --- |"]
    for c in tests.get("cases", []):
        lines.append(f"| {c['suite']}.{c['name']} | {c['file']} | {c['status']} |")
    lines += ["", "## How to run", "", "```", "cmake -S . -B build && cmake --build build",
              "ctest --test-dir build --output-on-failure", "```", ""]
    report = {"generated": datetime.now().isoformat(timespec="seconds"), "goals": goals,
              "tests": {k: tests.get(k) for k in ("total", "passed", "failed", "pass_rate", "cases")},
              "coverage": {**cov, "files": [{k: v for k, v in f.items() if k != "source"}
                                            for f in cov.get("files", [])]},
              "history": job.history}
    return {"CMakeLists.txt": cmake, "TEST_REPORT.md": "\n".join(lines),
            "coverage_report.json": json.dumps(report, indent=2)}


def cleanup_old_jobs(max_age_hours: float = 48) -> None:
    """Remove job folders left over from earlier sessions."""
    if not config.JOBS_DIR.is_dir():
        return
    limit = time.time() - max_age_hours * 3600
    for d in config.JOBS_DIR.iterdir():
        try:
            if d.is_dir() and d.stat().st_mtime < limit:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass
