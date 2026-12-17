"""
File:    backend/app/core/results_db.py
Project: AI Unit Test Generator
Purpose: The results database: one row per generation run that the user saved
         with "Save result to database" on the preview page. A row holds what
         is needed to compare runs later: project and target size, model,
         the user's additional request, time per round, pass/fail, coverage
         and the names of the failed tests. It is a SQLite file in the data
         folder (config.RESULTS_DB); columns added in a later version are
         added to an existing file automatically.
"""

from __future__ import annotations

import json
import os
import platform
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from .. import __version__, config
from ..providers import GenerationRequest
from . import git_service
from .project import PathError, SourceView, safe_join
from .test_runner import program_version

if TYPE_CHECKING:
    from .generator import Job

TABLE = "runs"

# Every column of the table, in order. README.md "Results database" explains
# each one: keep the two in step. Lists and objects are stored as JSON text,
# true/false as "yes"/"no", times in seconds.
COLUMNS: list[tuple[str, str]] = [
    # the run
    ("job_id", "TEXT UNIQUE"), ("saved_at", "TEXT"), ("started_at", "TEXT"), ("finished_at", "TEXT"),
    ("tool_version", "TEXT"), ("note", "TEXT"),
    # the project
    ("project_name", "TEXT"), ("project_path", "TEXT"), ("repo_name", "TEXT"), ("repo_url", "TEXT"),
    ("repo_branch", "TEXT"), ("repo_commit", "TEXT"), ("repo_uncommitted_changes", "TEXT"),
    ("project_source_files", "INTEGER"), ("project_lines", "INTEGER"),
    ("project_test_files", "INTEGER"), ("project_test_lines", "INTEGER"),
    # what was tested
    ("option", "TEXT"), ("target_commit", "TEXT"), ("base_commit", "TEXT"),
    ("targets", "TEXT"), ("target_count", "INTEGER"), ("target_files", "INTEGER"),
    ("target_lines", "INTEGER"), ("target_executable_lines", "INTEGER"),
    # the model and the request
    ("connector", "TEXT"), ("model", "TEXT"), ("temperature", "REAL"),
    ("user_request_given", "TEXT"), ("user_request", "TEXT"),
    # goals and build
    ("pass_goal", "REAL"), ("coverage_goal", "REAL"), ("max_repair_rounds", "INTEGER"),
    ("compiler", "TEXT"), ("cxx_std", "TEXT"), ("build_settings", "TEXT"), ("host", "TEXT"),
    # time and rounds
    ("total_seconds", "REAL"), ("prepare_seconds", "REAL"), ("model_seconds", "REAL"),
    ("build_run_seconds", "REAL"), ("rounds", "INTEGER"), ("round_seconds", "TEXT"),
    ("rounds_detail", "TEXT"), ("stop_reason", "TEXT"),
    # the result
    ("goals_met", "TEXT"), ("pass_goal_met", "TEXT"), ("coverage_goal_met", "TEXT"), ("build_ok", "TEXT"),
    ("test_files", "TEXT"), ("test_code_lines", "INTEGER"),
    ("tests_total", "INTEGER"), ("tests_passed", "INTEGER"), ("tests_failed", "INTEGER"),
    ("pass_rate", "REAL"), ("fail_rate", "REAL"), ("line_coverage", "REAL"), ("covered_lines", "INTEGER"),
    ("failed_tests", "TEXT"), ("test_program_crashed", "TEXT"), ("possible_bugs_flagged", "INTEGER"),
    ("first_build_ok", "TEXT"), ("first_pass_rate", "REAL"), ("first_line_coverage", "REAL"),
    ("tests_edited_by_user", "TEXT"), ("manual_runs", "INTEGER"),
]

_WHOLE_FILE = 10**8  # targets.resolve() marks "the whole file" with a huge last line


# ----------------------------------------------------------------------
def _connect() -> tuple[sqlite3.Connection, Path]:
    path = Path(config.RESULTS_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    cols = ", ".join(f"{name} {kind}" for name, kind in COLUMNS)
    con.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} (id INTEGER PRIMARY KEY AUTOINCREMENT, {cols})")
    have = {row[1] for row in con.execute(f"PRAGMA table_info({TABLE})")}
    for name, kind in COLUMNS:
        if name not in have:  # a file made by an older version of the tool
            con.execute(f"ALTER TABLE {TABLE} ADD COLUMN {name} {kind.replace(' UNIQUE', '')}")
    return con, path


def _sql(value):
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def save(record: dict) -> dict:
    """Write one run. Saving the same run (job_id) again updates its row."""
    names = [name for name, _ in COLUMNS]
    values = [_sql(record.get(name)) for name in names]
    try:
        con, path = _connect()
        with closing(con), con:
            found = con.execute(f"SELECT id FROM {TABLE} WHERE job_id = ?", (record["job_id"],)).fetchone()
            if found:
                con.execute(f"UPDATE {TABLE} SET {', '.join(f'{n} = ?' for n in names)} WHERE id = ?",
                            [*values, found[0]])
                return {"saved": True, "id": found[0], "updated": True, "path": str(path)}
            cur = con.execute(f"INSERT INTO {TABLE} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})",
                              values)
            return {"saved": True, "id": cur.lastrowid, "updated": False, "path": str(path)}
    except sqlite3.Error as exc:
        # For example "database is locked" while another program writes to it.
        raise OSError(f"Could not write the results database {config.RESULTS_DB}: {exc}") from exc


def rows() -> list[dict]:
    """All saved runs, oldest first (used by the tests and for exports)."""
    try:
        con, _ = _connect()
        with closing(con):
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute(f"SELECT * FROM {TABLE} ORDER BY id")]
    except sqlite3.Error as exc:
        raise OSError(f"Could not read the results database {config.RESULTS_DB}: {exc}") from exc


# ----------------------------------------------------------------------
def record_for(job: Job, note: str = "") -> dict:
    """The row for a finished job, as shown on its preview page."""
    if job.status != "done" or job.result is None:
        raise ValueError("Only a finished run can be saved to the results database")
    if job.busy:
        raise ValueError("Wait until the current run has finished")
    p = job.params
    result = job.result
    tests, cov, build = result["tests"], result["coverage"], result["build"]
    goals = job.goals(result)
    root = Path(p["project_root"])
    view = SourceView(job.source_root or root)

    model_rounds = [h for h in job.history if h["label"] != "manual run"]
    if job.unrun_round:
        model_rounds.append(job.unrun_round)
    detail = [{k: h.get(k) for k in ("round", "label", "model_seconds", "run_seconds", "build_ok", "tests",
                                     "passed", "pass_rate", "coverage", "note") if h.get(k) is not None}
              for h in model_rounds]
    first = model_rounds[0] if model_rounds else {}
    manual_runs = sum(1 for h in job.history if h["label"] == "manual run")

    repo = {"url": "", "name": "", "branch": "", "commit": "", "dirty": None}
    if git_service.is_repo(root):
        repo = git_service.repo_facts(root)
    if p["mode"] == "diff":  # the analysed code is the target commit, not the working tree
        repo.update(commit=p["target_commit"], dirty=False)

    project = _project_size(view)
    target_files, target_lines = _target_size(view, job.resolved)
    failed = [f"{c['suite']}.{c['name']}" for c in tests["cases"] if c["status"] != "passed"]
    settings = p["settings"]
    return {
        "job_id": job.id, "saved_at": _iso(datetime.now().timestamp()), "started_at": _iso(job.created),
        "finished_at": _iso(job.finished) if job.finished else "", "tool_version": __version__,
        "note": note.strip(),
        "project_name": root.name, "project_path": str(root), "repo_name": repo["name"], "repo_url": repo["url"],
        "repo_branch": repo["branch"], "repo_commit": repo["commit"],
        "repo_uncommitted_changes": "" if repo["dirty"] is None else repo["dirty"],
        **project,
        "option": p["mode"], "target_commit": p["target_commit"], "base_commit": p["base_commit"],
        "targets": [{"kind": t.kind, "label": t.label, "file": t.file} for t in p["targets"]],
        "target_count": len(p["targets"]), "target_files": target_files, "target_lines": target_lines,
        "target_executable_lines": cov["total"],
        # The generator sends every request with the default temperature.
        "connector": p["provider"], "model": p["model"], "temperature": GenerationRequest.temperature,
        "user_request_given": bool(p["user_request"]), "user_request": p["user_request"],
        "pass_goal": p["pass_goal"], "coverage_goal": p["coverage_goal"], "max_repair_rounds": job.max_rounds,
        "compiler": program_version(settings.cxx) or settings.cxx, "cxx_std": settings.cxx_std,
        "build_settings": asdict(settings), "host": _host(),
        "total_seconds": round(job.finished - job.created, 1) if job.finished else None,
        "prepare_seconds": job.prepare_seconds,
        "model_seconds": round(sum(h.get("model_seconds") or 0 for h in model_rounds), 1),
        "build_run_seconds": round(sum(h.get("run_seconds") or 0 for h in model_rounds), 1),
        "rounds": len(model_rounds),
        "round_seconds": [round((h.get("model_seconds") or 0) + (h.get("run_seconds") or 0), 1)
                          for h in model_rounds],
        "rounds_detail": detail, "stop_reason": job.stop_reason,
        "goals_met": goals["met"], "pass_goal_met": goals["pass_met"], "coverage_goal_met": goals["coverage_met"],
        "build_ok": build["ok"],
        "test_files": sorted(job.files), "test_code_lines": sum(_lines_of(t) for t in job.files.values()),
        "tests_total": tests["total"], "tests_passed": tests["passed"], "tests_failed": tests["failed"],
        "pass_rate": tests["pass_rate"], "fail_rate": round(100.0 - tests["pass_rate"], 2) if tests["total"] else 0.0,
        "line_coverage": cov["percent"], "covered_lines": cov["covered"],
        "failed_tests": failed, "test_program_crashed": bool(tests.get("crashed")),
        "possible_bugs_flagged": sum(t.count("POSSIBLE BUG") for t in job.files.values()),
        "first_build_ok": first.get("build_ok"), "first_pass_rate": first.get("pass_rate"),
        "first_line_coverage": first.get("coverage"),
        "tests_edited_by_user": manual_runs > 0, "manual_runs": manual_runs,
    }


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def _lines_of(text: str) -> int:
    return text.count("\n") + (1 if text and not text.endswith("\n") else 0)


def _count_lines(view: SourceView, rel: str) -> int:
    """Physical lines of a file (also of files too large to show)."""
    if view.commit:
        return _lines_of(view.read(rel) or "")
    try:
        count, last = 0, b"\n"
        with safe_join(view.root, rel).open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                count += chunk.count(b"\n")
                last = chunk[-1:]
        return count + (0 if last == b"\n" else 1)
    except (OSError, PathError):
        return 0


def _project_size(view: SourceView) -> dict:
    """C/C++ source and header files of the project and their lines; the
    project's own test files are counted separately as well."""
    sources = view.source_files()
    tests = view.test_files()
    with ThreadPoolExecutor(max_workers=8) as pool:  # a WSL project is read over a slow share
        counts = dict(zip(sources, pool.map(lambda rel: _count_lines(view, rel), sources)))
    return {"project_source_files": len(sources), "project_lines": sum(counts.values()),
            "project_test_files": len(tests), "project_test_lines": sum(counts.get(t, 0) for t in tests)}


def _target_size(view: SourceView, resolved: list) -> tuple[int, int]:
    """Files and source lines the target list stands for (a header target
    brings in the definitions in other files). A line counts once."""
    lines: dict[str, set[int]] = {}
    sizes: dict[str, int] = {}
    for r in resolved:
        for file, first, last in r.regions:
            if file not in sizes:
                sizes[file] = _count_lines(view, file)
            end = sizes[file] if last >= _WHOLE_FILE else min(last, sizes[file])
            lines.setdefault(file, set()).update(range(max(1, first), end + 1))
    return len(lines), sum(len(s) for s in lines.values())


def _host() -> str:
    """Operating system and processor: model speed depends on the machine."""
    cpu = platform.processor()
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                cpu = str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
        except OSError:
            pass
    elif Path("/proc/cpuinfo").is_file():
        for line in Path("/proc/cpuinfo").read_text(errors="replace").splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    system = f"{platform.system()} {platform.release()}"
    if os.name == "nt":
        # Python 3.10 reports Windows 11 as release "10"; the build number tells them apart.
        build = platform.version().rsplit(".", 1)[-1]
        if build.isdigit():
            system = f"Windows {11 if int(build) >= 22000 else platform.release()} (build {build})"
    return f"{system}, {cpu or platform.machine()}, {os.cpu_count()} threads"
