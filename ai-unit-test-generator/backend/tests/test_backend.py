"""
File:    backend/tests/test_backend.py
Project: AI Unit Test Generator
Purpose: Automated tests of the backend: C/C++ symbol parsing, git
         differences, target resolution, the build/run/coverage engine and
         complete generation jobs through every connector type (against a
         fake AI server), and the results database.
         Run from the project root:  python -m pytest backend/tests
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# Saved connector settings go to a throw-away file, never the user's real one.
os.environ["AIUTG_SETTINGS_FILE"] = str(Path(tempfile.mkdtemp()) / "model_settings.json")
sys.path.insert(0, str(ROOT / "backend"))

from app import config, providers, settings_store  # noqa: E402
from app.core import cpp_parser, git_service  # noqa: E402
from app.core.generator import manager  # noqa: E402
from app.core.project import SourceView, search  # noqa: E402
from app.core.targets import Target, resolve  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import fake_ai_server  # noqa: E402

PORT = 18765


@pytest.fixture(scope="session")
def sample(tmp_path_factory) -> str:
    dest = tmp_path_factory.mktemp("sample")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "create_sample_project.py"), str(dest)], check=True)
    config.ensure_dirs()
    return str(dest)


@pytest.fixture(scope="session")
def fake_ai():
    server = fake_ai_server.serve(PORT)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{PORT}"
    server.shutdown()


def wait(job, seconds: float = 180):
    end = time.time() + seconds
    while (job.status == "running" or job.busy) and time.time() < end:
        time.sleep(0.2)
    return job.snapshot()


def test_parser_reports_qualified_names():
    code = "namespace A { class B { public: int C(int x); }; }\nint A::B::C(int x) { return x; }\n"
    names = [(s.kind, s.display, s.is_definition) for s in cpp_parser.flatten(cpp_parser.parse_symbols(code))]
    assert ("class", "A::B", True) in names
    assert ("function", "A::B::C()", False) in names
    assert ("function", "A::B::C()", True) in names


def test_search_finds_files_classes_and_functions(sample):
    view = SourceView(sample)
    assert any(f["path"] == "src/string_utils.cpp" for f in search(view, "string")["files"])
    assert any(s["qualified_name"] == "bank::Account" for s in search(view, "account")["symbols"])
    assert any(s["display"] == "util::split()" for s in search(view, "split")["symbols"])


def test_git_diff_defaults_to_previous_commit(sample):
    commits = git_service.commits(sample, "main")
    assert len(commits) == 4
    base = git_service.resolve_base(sample, commits[0]["hash"], None)
    assert base == commits[1]["hash"]
    changed = {f["path"] for f in git_service.changed_files(sample, base, commits[0]["hash"])}
    assert changed == {"include/math_utils.h", "src/math_utils.c"}
    multi = {f["path"] for f in git_service.changed_files(sample, commits[3]["hash"], commits[0]["hash"])}
    assert "src/string_utils.cpp" in multi and "src/account.cpp" in multi


def test_header_declaration_resolves_to_definition(sample):
    view = SourceView(sample)
    target = Target("function", "include/math_utils.h", "gcd", 12, 12)
    regions = resolve(view, [target])[0].regions
    assert any(f == "src/math_utils.c" and b > a for f, a, b in regions)


def test_demo_job_meets_default_goals_and_saves(sample, tmp_path):
    job = manager.start({"project_root": sample, "provider": "demo", "pass_goal": "", "coverage_goal": None,
                         "targets": [{"kind": "file", "file": "src/math_utils.c"}]})
    snap = wait(job)
    assert snap["status"] == "done", snap["error"]
    assert snap["goals"] == {"pass_goal": 100.0, "coverage_goal": 85.0, "pass_met": True,
                             "coverage_met": True, "met": True}
    # Requirement 54: edits are run again and change the result.
    edited = {n: c + "\nTEST(Manual, Fails) { EXPECT_EQ(1, 2); }\n" for n, c in snap["files"].items()}
    manager.rerun(job, edited)
    snap = wait(job)
    assert snap["result"]["tests"]["failed"] == 1 and not snap["goals"]["met"]
    saved = manager.confirm(job, str(tmp_path / "out"), edited, False)
    assert saved["saved"] and (tmp_path / "out" / "test_math_utils.cpp").read_text().endswith("EXPECT_EQ(1, 2); }\n")
    assert manager.confirm(job, str(tmp_path / "out"), edited, False)["conflicts"]


def test_per_test_coverage_and_target_source(sample):
    job = manager.start({"project_root": sample, "provider": "demo",
                         "targets": [{"kind": "file", "file": "src/math_utils.c"}]})
    snap = wait(job)
    assert snap["status"] == "done", snap["error"]
    cov, cases = snap["result"]["coverage"], snap["result"]["tests"]["cases"]
    assert cov["per_test_complete"] is True
    files = {f["file"]: f for f in cov["files"]}
    assert "src/math_utils.c" in files and "gcd" in files["src/math_utils.c"]["source"]
    covered_overall = {(f, int(n)) for f, e in files.items() for n, c in e["lines"].items() if c > 0}
    per_test = {(f, n) for c in cases for f, ls in c["covers"].items() for n in ls}
    # Every line a single test covers is a covered target line, and together
    # the tests cover exactly what the full run covers.
    assert per_test == covered_overall
    assert all(c["covers"] for c in cases if c["status"] == "passed")
    assert len({tuple(sorted((f, tuple(ls)) for f, ls in c["covers"].items())) for c in cases}) > 1


def test_unreachable_goal_returns_current_result_with_notice(sample):
    job = manager.start({"project_root": sample, "provider": "demo", "max_rounds": 2, "mode": "diff",
                         "target_commit": git_service.commits(sample, "main")[1]["hash"],
                         "targets": [{"kind": "function", "file": "src/account.cpp",
                                      "name": "bank::Account::transferTo", "start_line": 36, "end_line": 45}]})
    snap = wait(job)
    assert snap["status"] == "done" and not snap["goals_met"]
    assert "coverage is" in snap["info"] and snap["files"]


def test_result_is_saved_to_results_database(sample, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from app.core import prompts, results_db
    from app.main import create_app

    monkeypatch.setattr(config, "RESULTS_DB", tmp_path / "results.db")
    request = "Write one TEST per function."
    job = manager.start({"project_root": sample, "provider": "demo", "user_request": request,
                         "targets": [{"kind": "file", "file": "src/math_utils.c"}]})
    snap = wait(job)
    assert snap["status"] == "done", snap["error"]
    assert snap["user_request"] == request and request in prompts.generation_prompt(job.contexts["test_math_utils.cpp"])
    assert all(h["model_seconds"] >= 0 and h["run_seconds"] > 0 for h in snap["history"])

    # The user adds a failing test and runs it; saving twice updates the same row.
    edited = {n: c + "\nTEST(Manual, Fails) { EXPECT_EQ(1, 2); }\n" for n, c in snap["files"].items()}
    manager.rerun(job, edited)
    wait(job)
    client = TestClient(create_app())
    first = client.post(f"/api/jobs/{job.id}/record", json={"note": "first try"}).json()
    second = client.post(f"/api/jobs/{job.id}/record", json={"note": "checked by hand"}).json()
    assert first["saved"] and not first["updated"] and second["updated"] and second["id"] == first["id"]

    [row] = results_db.rows()
    assert row["project_name"] == Path(sample).name and row["repo_branch"] == "main" and len(row["repo_commit"]) == 40
    assert row["repo_uncommitted_changes"] == "no" and row["option"] == "source"
    assert (row["connector"], row["user_request_given"], row["user_request"]) == ("demo", "yes", request)
    assert row["note"] == "checked by hand" and row["tests_edited_by_user"] == "yes" and row["manual_runs"] == 1
    assert json.loads(row["failed_tests"]) == ["Manual.Fails"] and row["tests_failed"] == 1
    assert row["pass_rate"] + row["fail_rate"] == pytest.approx(100)
    assert row["rounds"] == len(json.loads(row["round_seconds"])) == len(json.loads(row["rounds_detail"])) >= 1
    assert row["stop_reason"] == "goals met" and row["first_build_ok"] == "yes"
    source_lines = len(Path(sample, "src", "math_utils.c").read_text().splitlines())
    assert (row["target_count"], row["target_files"], row["target_lines"]) == (1, 1, source_lines)
    assert row["project_lines"] > row["target_lines"] > row["target_executable_lines"] > 0
    assert row["model_seconds"] + row["build_run_seconds"] <= row["total_seconds"] + 0.3


def test_results_database_gains_new_columns(monkeypatch, tmp_path):
    from app.core import results_db

    db = tmp_path / "old.db"
    with sqlite3.connect(db) as con:  # a file written by an older version of the tool
        con.execute("CREATE TABLE runs (id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT UNIQUE, model TEXT)")
        con.execute("INSERT INTO runs (job_id, model) VALUES ('old', 'm')")
    con.close()
    monkeypatch.setattr(config, "RESULTS_DB", db)
    results_db.save({"job_id": "new", "model": "n", "failed_tests": ["A.b"], "goals_met": True})
    rows = results_db.rows()
    assert [r["job_id"] for r in rows] == ["old", "new"]
    assert set(rows[0]) == {"id", *(name for name, _ in results_db.COLUMNS)}
    assert rows[1]["failed_tests"] == '["A.b"]' and rows[1]["goals_met"] == "yes"


@pytest.mark.parametrize("provider_id", ["ollama", "open-models", "openai", "anthropic"])
def test_repair_loop_through_each_connector(sample, fake_ai, provider_id):
    provider = providers.get(provider_id)
    base = fake_ai + ("/v1" if provider_id == "openai" else "")
    provider.configure(api_key="test-key", base_url=base)
    model = "qwen3.8:27b" if provider_id in ("ollama", "open-models") else "fake-model"
    job = manager.start({"project_root": sample, "provider": provider_id, "model": model,
                         "targets": [{"kind": "function", "file": "include/math_utils.h", "name": "gcd",
                                      "start_line": 12, "end_line": 12}]})
    snap = wait(job)
    assert snap["status"] == "done", snap["error"]
    # Round 1 has a compile error, round 2 a wrong expectation, round 3 is right.
    assert [h["build_ok"] for h in snap["history"]] == [False, True, True]
    assert snap["history"][1]["pass_rate"] < 100 and snap["goals_met"]
    assert snap["result"]["coverage"]["percent"] == 100.0


def test_open_model_catalog_has_ten_models(fake_ai):
    provider = providers.get("open-models")
    provider.configure(base_url=fake_ai)
    models = provider.list_models()
    assert len(models) == 10
    installed = {m.id for m in models if m.meta["installed"]}
    assert installed == {"qwen3.8:27b", "laguna-xs-2.1"}


def test_saved_connection_survives_restart_and_disconnect(fake_ai):
    from app.providers.anthropic_provider import AnthropicProvider

    settings_store.forget("anthropic")
    fresh = AnthropicProvider()
    fresh.load_saved()
    assert not fresh.status()[0]  # nothing is connected after installation

    with pytest.raises(providers.ProviderError, match="rejected"):
        fresh.connect(api_key="wrong-key", base_url=fake_ai)
    assert not fresh.api_key and settings_store.load("anthropic") == {}  # bad keys are not saved

    fresh.connect(api_key="test-key", base_url=fake_ai)
    raw = settings_store.settings_file().read_text(encoding="utf-8")
    if os.name == "nt":
        assert "test-key" not in raw  # encrypted for the Windows account
    assert json.loads(raw)["providers"]["anthropic"]["base_url"] == fake_ai

    reopened = AnthropicProvider()  # the next start of the app
    reopened.load_saved()
    assert reopened.status()[0] and reopened.key_source == "saved" and reopened.base_url == fake_ai
    assert [m.id for m in reopened.list_models()] == ["fake-model"]

    reopened.disconnect()
    again = AnthropicProvider()
    again.load_saved()
    assert not again.api_key and again.base_url == "https://api.anthropic.com"


@pytest.mark.skipif(os.name != "nt", reason="the PATH order only matters for Windows DLL loading")
def test_compiler_folder_is_moved_to_front_of_path(monkeypatch, tmp_path):
    from app.core import test_runner

    compiler = tmp_path / "ucrt64" / "bin"
    compiler.mkdir(parents=True)
    (compiler / "g++.exe").write_bytes(b"")
    other = str(tmp_path / "git" / "mingw64" / "bin")   # e.g. Git Bash's folder with other runtime DLLs
    # Already on PATH, but behind the other folder and with a trailing slash.
    monkeypatch.setenv("PATH", os.pathsep.join([other, str(compiler) + "\\", r"C:\Windows"]))
    test_runner._add_compiler_to_path(str(compiler / "g++.exe"))  # noqa: SLF001
    parts = os.environ["PATH"].split(os.pathsep)
    assert parts[0] == str(compiler.resolve()) and parts[1:] == [other, r"C:\Windows"]


def test_project_test_files_are_recognised(tmp_path):
    from app.core.project import is_test_path, is_test_text

    tests = ["tests/helpers.hpp", "Testing/x.cpp", "src/unit_tests/a.c", "test.cpp", "test_math.cpp", "math_test.cpp",
             "math-tests.cpp", "math.test.cpp", "math_unittest.cpp", "AccountTest.cpp", "AccountTests.hpp", "TestAccount.cpp"]
    code = ["src/latest.cpp", "contest.cpp", "Contest.cpp", "testbench.c", "attestation.cpp", "LATEST.H", "src/protest_utils.cpp"]
    assert [p for p in tests if not is_test_path(p)] == []
    assert [p for p in code if is_test_path(p)] == []
    assert is_test_text("#include <gtest/gtest.h>\n") and is_test_text('  #  include "catch2/catch_all.hpp"\n')
    assert is_test_text("#include <doctest/doctest.h>\n") and is_test_text("#include <unity.h>\n")
    assert is_test_text("﻿#include <gtest/gtest.h>\n")   # saved with a byte order mark
    assert not is_test_text("// #include <gtest/gtest.h>\n#include <vector>\n")

    # The file tree marks them; content counts too (src/checks.cpp has no test-like name).
    for rel, text in {"src/a.cpp": "int a() { return 1; }\n", "src/checks.cpp": "#include <gtest/gtest.h>\nTEST(A, B) {}\n",
                      "tests/c.cpp": "int c;\n", "README.md": "#include <gtest/gtest.h>\n"}.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)

    def flags(node):
        return [(n["path"], n.get("test", False)) for n in node["children"]] if node["type"] == "dir" else []

    tree = SourceView(str(tmp_path)).tree()
    marked = {path: test for d in tree["children"] for path, test in ([(d["path"], d.get("test", False))] + flags(d))}
    assert marked["src/a.cpp"] is False and marked["src/checks.cpp"] is True and marked["tests/c.cpp"] is True
    assert marked["README.md"] is False   # only source files are checked
