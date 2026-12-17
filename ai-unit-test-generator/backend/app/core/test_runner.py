"""
File:    backend/app/core/test_runner.py
Project: AI Unit Test Generator
Purpose: Builds the project sources and the GoogleTest test files with gcov
         instrumentation, runs the tests, and reports pass/fail results and
         line coverage over the target list.

How it works
------------
1. ``Workspace.prepare`` compiles every project source file (except files
   with ``main`` and existing test folders) once, with ``--coverage -O0``.
2. ``Workspace.run`` compiles the given test files, links everything with
   GoogleTest, runs the binary (``--gtest_output=json``) and then calls
   ``gcov --json-format`` on the produced ``.gcda`` files.
3. Coverage is counted only on the line regions of the targets.
4. Each test is then run once more on its own (``--gtest_filter``, with the
   ``.gcda`` counters reset before every run) to record which target lines
   that single test covers. The preview page uses this to highlight the
   lines of a clicked test case.
"""

from __future__ import annotations

import fnmatch
import gzip
import json
import os
import posixpath
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .. import config
from . import cpp_parser, gtest_setup
from .process import NO_WINDOW
from .project import SourceView, is_test_path, is_test_text
from .targets import ResolvedTarget

Log = Callable[[str], None]
# Folders besides the test folders (project.TEST_DIR_NAMES) whose code is not
# built with the project: other programs, examples and bundled libraries.
_SKIPPED_DIR_NAMES = {"benchmark", "benchmarks", "example", "examples", "third_party", "3rdparty",
                      "external", "vendor", "fuzz"}
# Limits for measuring the coverage of every test on its own.
_PER_TEST_MAX_TESTS = 500
_PER_TEST_BUDGET_SECONDS = 240.0


@dataclass
class BuildSettings:
    """Options from the "Build settings" dialog."""

    cxx: str = config.DEFAULT_CXX
    cc: str = config.DEFAULT_CC
    gcov: str = config.DEFAULT_GCOV
    cxx_std: str = "c++17"
    extra_flags: list[str] = field(default_factory=list)
    include_dirs: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    build_scope: str = "all"        # "all" project sources | "targets" only
    test_timeout: int = 120         # seconds for one run of the test binary

    @classmethod
    def from_dict(cls, d: dict | None) -> "BuildSettings":
        d = d or {}

        def words(v) -> list[str]:
            if isinstance(v, str):
                return [w for w in re.split(r"[\s,;]+", v) if w]
            return [str(w) for w in (v or []) if str(w).strip()]

        return cls(
            cxx=(d.get("cxx") or config.DEFAULT_CXX).strip(),
            cc=(d.get("cc") or config.DEFAULT_CC).strip(),
            gcov=(d.get("gcov") or config.DEFAULT_GCOV).strip(),
            cxx_std=(d.get("cxx_std") or "c++17").strip(),
            extra_flags=words(d.get("extra_flags")),
            include_dirs=words(d.get("include_dirs")),
            exclude=words(d.get("exclude")),
            build_scope=d.get("build_scope") if d.get("build_scope") in ("all", "targets") else "all",
            test_timeout=max(5, min(3600, int(d.get("test_timeout") or 120))),
        )


def _run(cmd: list[str], cwd: Path, timeout: int = 600) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout, **NO_WINDOW)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    except subprocess.TimeoutExpired as exc:
        out = ((exc.stdout or b"") + (exc.stderr or b"")).decode("utf-8", "replace")
        return -999, out + f"\n[timed out after {timeout} s]"
    except FileNotFoundError:
        return -998, f"Program not found: {cmd[0]}"


class Workspace:
    """A build folder for one generation job."""

    def __init__(self, job_dir: Path, source_root: Path, resolved: list[ResolvedTarget],
                 settings: BuildSettings) -> None:
        self.job_dir = job_dir
        self.root = source_root.resolve()
        self.view = SourceView(self.root)
        self.resolved = resolved
        self.settings = settings
        self.build = job_dir / "build"
        self.tests_dir = job_dir / "tests"
        self.proj_objects: list[Path] = []
        self.warnings: list[str] = []
        self.gtest: gtest_setup.GTest | None = None
        self._include_flags: list[str] = []

    # ------------------------------------------------------------------
    def include_dirs(self) -> list[str]:
        """Project root, every folder with headers and all their parents."""
        dirs: list[str] = ["."]
        for rel in self.view.files():
            if not rel.lower().endswith((".h", ".hpp", ".hh", ".hxx", ".inc", ".ipp", ".tpp")):
                continue
            parts = rel.split("/")[:-1]
            for i in range(len(parts), 0, -1):
                d = "/".join(parts[:i])
                if d not in dirs:
                    dirs.append(d)
        for extra in self.settings.include_dirs:
            if extra not in dirs:
                dirs.append(extra)
        return dirs

    def _project_sources(self) -> list[str]:
        target_files = {f for r in self.resolved for f in r.files()}
        target_stems = {Path(f).stem for f in target_files}
        sources: list[str] = []
        for rel in self.view.files():
            if not rel.lower().endswith(config.IMPL_EXTENSIONS):
                continue
            if rel in target_files:
                sources.append(rel)
                continue
            # The project's own tests (same rules as "Select all source files").
            if set(p.lower() for p in rel.split("/")[:-1]) & _SKIPPED_DIR_NAMES or is_test_path(rel):
                continue
            if any(fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat.rstrip("/") + "/*")
                   for pat in self.settings.exclude):
                continue
            if self.settings.build_scope == "targets" and Path(rel).stem not in target_stems:
                continue
            text = self.view.read(rel)
            if text is None:
                continue
            if cpp_parser.has_main(text) or is_test_text(text):
                continue
            sources.append(rel)
        return sources

    def _compile_cmd(self, src: Path, obj: Path, is_c: bool) -> list[str]:
        s = self.settings
        cmd = [s.cc if is_c else s.cxx]
        if not is_c:
            cmd.append(f"-std={s.cxx_std}")
        cmd += ["-O0", "-g", "--coverage", "-fno-inline", "-w", "-pthread", *self._include_flags]
        if not is_c:
            cmd += self.gtest.compile_flags() if self.gtest else []
        cmd += [*s.extra_flags, "-c", str(src), "-o", str(obj)]
        return cmd

    def prepare(self, log: Log) -> None:
        """Compile the project's own sources once (kept for all later runs)."""
        _add_compiler_to_path(self.settings.cxx)
        self.gtest = gtest_setup.ensure(self.settings.cxx, log)
        self._include_flags = []
        for d in self.include_dirs():
            p = Path(d)
            self._include_flags.append(f"-I{p if p.is_absolute() else self.root / d}")
        self._include_flags.append(f"-I{self.tests_dir}")
        shutil.rmtree(self.build, ignore_errors=True)
        (self.build / "proj").mkdir(parents=True)
        (self.build / "tests").mkdir(parents=True)
        self.tests_dir.mkdir(parents=True, exist_ok=True)

        sources = self._project_sources()
        log(f"Compiling {len(sources)} project source file(s) with gcov instrumentation")
        target_files = {f for r in self.resolved for f in r.files()}

        def compile_one(item: tuple[int, str]) -> tuple[str, Path, int, str]:
            i, rel = item
            obj = self.build / "proj" / f"{i:04d}_{Path(rel).stem}.o"
            code, out = _run(self._compile_cmd(self.root / rel, obj, rel.lower().endswith(".c")), self.build)
            return rel, obj, code, out

        with ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 2))) as pool:
            for rel, obj, code, out in pool.map(compile_one, enumerate(sources)):
                if code == 0:
                    self.proj_objects.append(obj)
                else:
                    kind = "TARGET FILE" if rel in target_files else "project file"
                    self.warnings.append(f"Could not compile {kind} {rel} (left out of the build):\n"
                                         + _tail(out, 1500))
                    log(f"  warning: {rel} did not compile and is left out")

    # ------------------------------------------------------------------
    def run(self, test_files: dict[str, str], log: Log) -> dict:
        """Build and run the given tests; return results and coverage."""
        started = time.time()
        shutil.rmtree(self.tests_dir, ignore_errors=True)
        self.tests_dir.mkdir(parents=True)
        shutil.rmtree(self.build / "tests", ignore_errors=True)
        (self.build / "tests").mkdir(parents=True)
        for gcda in self.build.rglob("*.gcda"):
            gcda.unlink()

        file_errors: dict[str, str] = {}
        objects: list[Path] = []
        log(f"Compiling {len(test_files)} test file(s)")
        for name, content in test_files.items():
            src = self.tests_dir / name
            src.write_text(content, encoding="utf-8")
            obj = self.build / "tests" / (Path(name).stem + ".o")
            cmd = self._compile_cmd(src, obj, False)
            cmd.remove("-w")
            cmd.insert(1, "-fmax-errors=15")
            code, out = _run(cmd, self.build)
            if code == 0:
                objects.append(obj)
            else:
                file_errors[name] = _tail(self._short(out), 6000)
                log(f"  {name}: compile error")

        build = {"ok": not file_errors, "stage": "compile" if file_errors else "",
                 "file_errors": file_errors, "link_error": "", "warnings": self.warnings}
        tests = {"total": 0, "passed": 0, "failed": 0, "pass_rate": 0.0, "cases": [], "crashed": False,
                 "output": ""}
        coverage = self._coverage({})

        binary = self.build / ("unit_tests.exe" if os.name == "nt" else "unit_tests")
        if objects:
            binary.unlink(missing_ok=True)
            code, out = _run([self.settings.cxx, "--coverage", *map(str, objects),
                              *map(str, self.proj_objects), *self.settings.extra_flags,
                              *self.gtest.link_flags(), "-o", str(binary)], self.build)
            if code != 0:
                build.update(ok=False, stage="link", link_error=_tail(self._short(out), 6000))
                log("  link error")
            else:
                log("Running tests")
                tests = self._run_tests(binary, log)
                log("Collecting coverage with gcov")
                coverage = self._coverage(self._gcov())
                if tests["cases"]:
                    coverage["per_test_complete"] = self._per_test_coverage(binary, tests["cases"], log)

        return {"build": build, "tests": tests, "coverage": coverage,
                "duration": round(time.time() - started, 1)}

    def _short(self, text: str) -> str:
        """Make compiler output easier to read: project-relative paths."""
        return text.replace(str(self.tests_dir) + os.sep, "").replace(str(self.root) + os.sep, "")

    # -- tests -----------------------------------------------------------
    def _run_tests(self, binary: Path, log: Log) -> dict:
        report = self.build / "gtest_report.json"
        report.unlink(missing_ok=True)
        code, out = _run([str(binary), f"--gtest_output=json:{report}", "--gtest_color=no"],
                         self.build, timeout=self.settings.test_timeout)
        cases = _read_report(report)
        crashed = False
        if cases is None:
            # The binary crashed or hung before writing its report: run every
            # test in its own process so one bad test cannot hide the others.
            crashed = True
            log("  test program crashed or timed out - running each test separately")
            cases = []
            _, listing = _run([str(binary), "--gtest_list_tests"], self.build, timeout=60)
            names = _parse_list(listing)
            per_test = max(5, min(60, self.settings.test_timeout))
            outputs = []
            for full in names[:2000]:
                one = self.build / "gtest_one.json"
                one.unlink(missing_ok=True)
                c, o = _run([str(binary), f"--gtest_filter={full}", f"--gtest_output=json:{one}",
                             "--gtest_color=no"], self.build, timeout=per_test)
                got = _read_report(one)
                if got:
                    cases.extend(got)
                else:
                    suite, _, name = full.partition(".")
                    why = "timed out" if c == -999 else f"crashed (exit code {c})"
                    cases.append({"id": full, "suite": suite, "name": name, "status": "failed", "time": 0.0,
                                  "file": "", "line": 0, "message": f"Test {why}.\n" + _tail(o, 1500)})
                    outputs.append(o)
            out = out + "\n" + "\n".join(outputs)
        passed = sum(1 for c in cases if c["status"] == "passed")
        total = len(cases)
        for c in cases:
            c["file"] = Path(c["file"]).name if c.get("file") else ""
        return {"total": total, "passed": passed, "failed": total - passed,
                "pass_rate": round(100.0 * passed / total, 2) if total else 0.0,
                "cases": cases, "crashed": crashed, "output": _tail(out, 20000)}

    # -- coverage --------------------------------------------------------
    def _per_test_coverage(self, binary: Path, cases: list[dict], log: Log) -> bool:
        """Set ``case["covers"] = {file: [lines]}`` (target lines the test hits
        when run alone). Returns False if limits stopped it early; cases that
        were not measured get ``covers = None``."""
        regions: dict[str, list[tuple[int, int]]] = {}
        for r in self.resolved:
            for file, first, last in r.regions:
                regions.setdefault(file, []).append((first, last))
        per_test = max(5, min(60, self.settings.test_timeout))
        started = time.time()
        complete = True
        log(f"Measuring the coverage of each of the {len(cases)} test(s)")
        for i, case in enumerate(cases):
            if i >= _PER_TEST_MAX_TESTS or time.time() - started > _PER_TEST_BUDGET_SECONDS:
                complete = False
                for rest in cases[i:]:
                    rest["covers"] = None
                log(f"  per-test coverage stopped after {i} tests (time or count limit)")
                break
            for gcda in self.build.rglob("*.gcda"):
                gcda.unlink()
            _run([str(binary), f"--gtest_filter={case.get('id') or case['suite'] + '.' + case['name']}",
                  "--gtest_color=no"], self.build, timeout=per_test)
            covers: dict[str, list[int]] = {}
            for file, lines in self._gcov().items():
                spans = regions.get(file)
                if not spans:
                    continue
                hit = sorted(n for n, c in lines.items() if c > 0 and any(a <= n <= b for a, b in spans))
                if hit:
                    covers[file] = hit
            case["covers"] = covers
        return complete

    def _gcov(self) -> dict[str, dict[int, int]]:
        """Run gcov on all .gcda files -> {relative file: {line: hit count}}."""
        merged: dict[str, dict[int, int]] = {}
        gcdas = sorted(self.build.rglob("*.gcda"))

        def one(gcda: Path) -> None:
            # Each run writes <name>.gcov.json.gz into the .gcda's own folder;
            # names are unique per object, so the runs can go in parallel.
            _run([self.settings.gcov, "--json-format",
                  "--object-directory", str(gcda.parent), str(gcda)], gcda.parent, timeout=120)

        with ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 2))) as pool:
            list(pool.map(one, gcdas))
        for gz in self.build.rglob("*.gcov.json.gz"):
            try:
                data = json.loads(gzip.decompress(gz.read_bytes()).decode("utf-8", "replace"))
            except (OSError, ValueError):
                continue
            finally:
                gz.unlink(missing_ok=True)
            cwd = Path(data.get("current_working_directory") or self.build)
            for f in data.get("files", []):
                rel = self._project_relative(f.get("file", ""), cwd)
                if rel is None:
                    continue  # system header, GoogleTest or the test file itself
                lines = merged.setdefault(rel, {})
                for ln in f.get("lines", []):
                    n = int(ln.get("line_number", 0))
                    lines[n] = lines.get(n, 0) + int(ln.get("count", 0))
        return merged

    def _project_relative(self, name: str, cwd: Path) -> str | None:
        """Project-relative posix path of a source file named by gcov, or
        None when it is outside the project.

        Matched as text first: MSYS2's gcov writes a UNC path such as
        \\\\wsl.localhost\\Ubuntu\\home\\x\\f.cpp as /wsl.localhost/Ubuntu/home/x/f.cpp
        (one slash lost), which Windows would read as a different path."""
        flat = posixpath.normpath(name.replace("\\", "/")).lstrip("/")
        root = self.root.as_posix().strip("/")
        fold = (lambda s: s.lower()) if os.name == "nt" else (lambda s: s)
        if flat and fold(flat).startswith(fold(root) + "/"):
            return flat[len(root) + 1:]
        p = Path(name)
        if not p.is_absolute():
            p = cwd / p
        try:
            return p.resolve().relative_to(self.root).as_posix()
        except (ValueError, OSError):
            return None

    def _coverage(self, hits: dict[str, dict[int, int]]) -> dict:
        """Line coverage over the target list (requirement 17)."""
        all_lines: dict[tuple[str, int], int] = {}
        per_target = []
        for r in self.resolved:
            lines: dict[tuple[str, int], int] = {}
            for file, first, last in r.regions:
                for n, count in hits.get(file, {}).items():
                    if first <= n <= last:
                        lines[(file, n)] = count
            all_lines.update(lines)
            covered = sum(1 for c in lines.values() if c > 0)
            uncovered: dict[str, list[int]] = {}
            for (file, n), c in sorted(lines.items()):
                if c == 0:
                    uncovered.setdefault(file, []).append(n)
            per_target.append({**r.target.to_dict(), "covered": covered, "total": len(lines),
                               "percent": _pct(covered, len(lines)),
                               "uncovered": [{"file": f, "lines": ls} for f, ls in uncovered.items()]})
        covered = sum(1 for c in all_lines.values() if c > 0)
        files: dict[str, dict] = {}
        for (file, n), c in all_lines.items():
            entry = files.setdefault(file, {"file": file, "covered": 0, "total": 0, "lines": {}})
            entry["total"] += 1
            entry["covered"] += 1 if c > 0 else 0
            entry["lines"][str(n)] = c
        for entry in files.values():
            entry["percent"] = _pct(entry["covered"], entry["total"])
            # The code that was built, for the "Target code" view of the preview page.
            entry["source"] = self.view.read(entry["file"]) or ""
        return {"covered": covered, "total": len(all_lines), "percent": _pct(covered, len(all_lines)),
                "targets": per_target, "files": sorted(files.values(), key=lambda e: e["file"])}


def _add_compiler_to_path(cxx: str) -> None:
    """On Windows the linker, gcov and the test program load the compiler's
    runtime DLLs (libstdc++-6.dll, libwinpthread-1.dll, ...) through PATH;
    they sit next to g++.exe. Put that folder *first* on PATH, also when
    g++ was given as a full path in Build settings. Being on PATH is not
    enough: Git Bash puts C:/Program Files/Git/mingw64/bin, which has its
    own, different copies of those DLLs, in front of it, and then ld exits
    with "ld returned 116 exit status" without any message."""
    if os.name != "nt":
        return
    exe = shutil.which(cxx)
    if not exe:
        return
    folder = str(Path(exe).resolve().parent)
    key = os.path.normcase(folder)
    rest = [p for p in os.environ.get("PATH", "").split(os.pathsep)
            if p and os.path.normcase(os.path.normpath(p)) != key]
    os.environ["PATH"] = os.pathsep.join([folder, *rest])


def _pct(covered: int, total: int) -> float:
    return round(100.0 * covered / total, 2) if total else 0.0


def _tail(text: str, limit: int) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[:limit] + "\n... (truncated)"


def _read_report(path: Path) -> list[dict] | None:
    """Parse a GoogleTest JSON report into a flat list of test cases."""
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    cases: list[dict] = []
    for suite in data.get("testsuites", []):
        for t in suite.get("testsuite", []):
            if t.get("status") == "NOTRUN" and t.get("result") != "SKIPPED":
                continue
            failures = t.get("failures") or []
            skipped = t.get("result") == "SKIPPED"
            status = "failed" if failures else ("skipped" if skipped else "passed")
            try:
                seconds = float(str(t.get("time", "0")).rstrip("s"))
            except ValueError:
                seconds = 0.0
            name = t.get("name", "")
            if t.get("value_param"):
                name += f" [{t['value_param']}]"
            cases.append({
                "id": f"{suite.get('name', '')}.{t.get('name', '')}",  # --gtest_filter name
                "suite": suite.get("name", ""), "name": name, "status": status,
                "time": seconds, "file": t.get("file", ""), "line": t.get("line", 0),
                "message": _tail("\n".join(f.get("failure", "") for f in failures), 3000),
            })
    return [c for c in cases if c["status"] != "skipped"] if cases else ([] if "testsuites" in data else None)


def _parse_list(listing: str) -> list[str]:
    names: list[str] = []
    suite = ""
    for line in listing.splitlines():
        if not line.strip() or line.startswith("Running main"):
            continue
        if not line.startswith(" "):
            suite = line.split("#")[0].strip()
        elif suite:
            names.append(suite + line.split("#")[0].strip())
    return names


def program_version(cmd: str) -> str | None:
    """First line of ``cmd --version``; None when the program is not found."""
    if not shutil.which(cmd):
        return None
    code, out = _run([cmd, "--version"], Path.cwd(), timeout=15)
    return out.splitlines()[0].strip() if code == 0 and out.strip() else cmd


def toolchain_status(settings: BuildSettings | None = None) -> dict:
    """Which external programs are available (shown in the GUI)."""
    s = settings or BuildSettings()
    gt = gtest_setup.find()
    return {"cxx": program_version(s.cxx), "cc": program_version(s.cc), "gcov": program_version(s.gcov),
            "git": program_version("git"), "googletest": gt.source if gt else None}
