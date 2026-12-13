"""
File:    backend/app/core/project.py
Project: AI Unit Test Generator
Purpose: Read access to a project, either the files on disk (source code
         based option) or the files of one git commit (difference based
         option). Also builds the file tree, the symbol index used by the
         search bar, recognises the project's own test files, and guards
         every path against leaving the project.
"""

from __future__ import annotations

import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import config
from . import cpp_parser, git_service
from .cpp_parser import Symbol


class PathError(ValueError):
    """Raised for paths outside the allowed area."""


def resolve_path(path: Path) -> Path:
    """Absolute, normalised form of a folder the user chose."""
    return path.expanduser().resolve()


def safe_join(root: Path, rel: str) -> Path:
    """Join a relative path to the project root, refusing ``..`` escapes."""
    full = (root / rel).resolve()
    if full != root and root not in full.parents:
        raise PathError("Path is outside the project")
    return full


def is_source(path: str) -> bool:
    return path.lower().endswith(config.SOURCE_EXTENSIONS)


# ---- test files ------------------------------------------------------------
# Used by "Select all source files" (tests are not targets) and by the build,
# which leaves the project's own tests out.

# Folders that hold tests (compared in lower case).
TEST_DIR_NAMES = frozenset({"test", "tests", "testing", "unittest", "unittests", "unit_test", "unit_tests",
                            "unit-tests", "utest", "utests", "gtest", "googletest", "googlemock"})
# Includes of C/C++ test frameworks: GoogleTest/GoogleMock, Catch2, doctest,
# Boost.Test, CppUTest, CppUnit, Qt Test, Unity, cmocka, Criterion. (﻿:
# files saved with a byte order mark, as Visual Studio often does.)
_TEST_INCLUDE = re.compile(r'^[﻿ \t]*#[ \t]*include[ \t]*[<"](?:gtest/|gmock/|catch2/|catch\.hpp|doctest|boost/test/'
                           r'|CppUTest/|cppunit/|QtTest|QTest|unity\.h|cmocka\.h|criterion/)', re.M)
# How much of a file is searched for those includes (they are at the top).
_TEST_HEAD_BYTES = 65536


def is_test_path(rel: str) -> bool:
    """True when the folder or file name marks a test: tests/..., test_foo.cpp,
    foo_test.cpp, foo-tests.cpp, foo.test.cpp, foo_unittest.cpp, FooTest.cpp,
    TestFoo.cpp. Names like latest.cpp, contest.cpp or testbench.cpp are not."""
    parts = rel.split("/")
    if any(p.lower() in TEST_DIR_NAMES for p in parts[:-1]):
        return True
    stem = parts[-1].rsplit(".", 1)[0]
    low = stem.lower()
    return bool(re.fullmatch(r"tests?(?:[_\-.].*)?", low)              # test.cpp, test_foo.cpp
                or re.fullmatch(r".+[_\-.](?:unit)?tests?", low)        # foo_test.cpp, foo.unittests.cpp
                or re.fullmatch(r".*[a-z0-9]Tests?", stem)               # FooTest.cpp, FooTests.cpp
                or re.fullmatch(r"Tests?[A-Z0-9_].*", stem))             # TestFoo.cpp


def is_test_text(text: str) -> bool:
    """True when the code includes a C/C++ test framework."""
    return bool(_TEST_INCLUDE.search(text[:_TEST_HEAD_BYTES]))


class SourceView:
    """The project's files as seen on disk (commit=None) or at a git commit."""

    def __init__(self, root: str | Path, commit: str | None = None) -> None:
        self.root = resolve_path(Path(root))
        if not self.root.is_dir():
            raise PathError(f"Not a directory: {self.root}")
        self.commit = commit or None
        self._files: list[str] | None = None

    # -- files -----------------------------------------------------------
    def files(self) -> list[str]:
        """Relative POSIX paths of all files (ignored build folders skipped)."""
        if self._files is not None:
            return self._files
        if self.commit:
            self._files = [f for f in git_service.list_files(str(self.root), self.commit)
                           if not (set(f.split("/")[:-1]) & config.IGNORED_DIRS)]
            return self._files
        found: list[str] = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = sorted(d for d in dirnames if d not in config.IGNORED_DIRS)
            rel_dir = Path(dirpath).relative_to(self.root).as_posix()
            for name in sorted(filenames):
                found.append(name if rel_dir == "." else f"{rel_dir}/{name}")
                if len(found) >= config.MAX_TREE_ENTRIES:
                    self._files = found
                    return found
        self._files = found
        return found

    def source_files(self) -> list[str]:
        return [f for f in self.files() if is_source(f)]

    def read(self, rel: str) -> str | None:
        """Text of a file, or None when missing, too large or binary."""
        if self.commit:
            return git_service.show(str(self.root), self.commit, rel)
        try:
            full = safe_join(self.root, rel)
            if not full.is_file() or full.stat().st_size > config.MAX_VIEW_BYTES:
                return None
            data = full.read_bytes()
        except (OSError, PathError):
            return None
        if b"\0" in data[:4096]:
            return None
        return data.decode("utf-8", "replace")

    def _head(self, rel: str) -> str:
        """The first bytes of a file as text ("" when unreadable)."""
        if self.commit:
            return (self.read(rel) or "")[:_TEST_HEAD_BYTES]
        try:
            with safe_join(self.root, rel).open("rb") as f:
                return f.read(_TEST_HEAD_BYTES).decode("utf-8", "replace")
        except (OSError, PathError):
            return ""

    def test_files(self) -> set[str]:
        """Source files that are the project's own tests (by folder, name or
        content). The content check reads only the start of each file, in
        parallel: a project inside WSL is read through a slow network share."""
        sources = self.source_files()
        found = {rel for rel in sources if is_test_path(rel)}
        rest = [rel for rel in sources if rel not in found]
        with ThreadPoolExecutor(max_workers=8) as pool:
            found.update(rel for rel, head in zip(rest, pool.map(self._head, rest)) if is_test_text(head))
        return found

    def tree(self) -> dict:
        """Nested folders/files structure for the explorer panel. Source
        files that are tests carry ``"test": true``."""
        tests = self.test_files()
        root: dict = {"name": self.root.name, "path": "", "type": "dir", "children": {}}
        for rel in self.files():
            node = root
            parts = rel.split("/")
            for i, part in enumerate(parts[:-1]):
                node = node["children"].setdefault(
                    part, {"name": part, "path": "/".join(parts[: i + 1]), "type": "dir", "children": {}})
            node["children"][parts[-1]] = {"name": parts[-1], "path": rel, "type": "file",
                                           "source": is_source(rel), **({"test": True} if rel in tests else {})}

        def finish(n: dict) -> dict:
            if n["type"] == "dir":
                kids = [finish(c) for c in n["children"].values()]
                kids.sort(key=lambda c: (c["type"] != "dir", c["name"].lower()))
                n["children"] = kids
            return n

        return finish(root)

    # -- symbols ---------------------------------------------------------
    def symbols(self, rel: str) -> list[Symbol]:
        return _symbol_cache.get(self, rel)

    def index(self) -> dict[str, list[Symbol]]:
        """Symbols of every source file: {relative path: symbol trees}."""
        return {rel: self.symbols(rel) for rel in self.source_files()}


class _SymbolCache:
    """Parsed symbols per file, reused until the file changes."""

    def __init__(self) -> None:
        self._data: dict[tuple, list[Symbol]] = {}
        self._lock = threading.Lock()

    def get(self, view: SourceView, rel: str) -> list[Symbol]:
        if view.commit:
            key: tuple = (str(view.root), view.commit, rel)
        else:
            try:
                st = safe_join(view.root, rel).stat()
            except (OSError, PathError):
                return []
            key = (str(view.root), rel, st.st_mtime_ns, st.st_size)
        with self._lock:
            if key in self._data:
                return self._data[key]
        text = view.read(rel)
        symbols: list[Symbol] = []
        if text is not None and len(text) <= config.MAX_PARSE_BYTES:
            try:
                symbols = cpp_parser.parse_symbols(text)
            except Exception:  # a parser problem must never break the GUI
                symbols = []
        with self._lock:
            if len(self._data) > 50_000:
                self._data.clear()
            self._data[key] = symbols
        return symbols


_symbol_cache = _SymbolCache()


def search(view: SourceView, query: str, restrict: dict[str, set[int] | None] | None = None,
           limit: int = 200) -> dict:
    """Search source files, classes and functions by name (requirements 24, 44).

    ``restrict`` limits the search to the given files; when a file maps to a
    set of line numbers only symbols touching those lines are returned
    (used for "symbols subject to differences").
    """
    q = query.strip().lower()
    files: list[dict] = []
    symbols: list[dict] = []
    if not q:
        return {"files": files, "symbols": symbols}
    candidates = view.source_files() if restrict is None else [f for f in restrict if is_source(f)]
    for rel in candidates:
        if q in rel.lower():
            files.append({"path": rel, "name": rel.split("/")[-1]})
        lines = restrict.get(rel) if restrict is not None else None
        for sym in cpp_parser.flatten(view.symbols(rel)):
            if sym.kind == "namespace" or q not in sym.qualified_name.lower():
                continue
            if lines is not None and not any(sym.start_line <= n <= sym.end_line for n in lines):
                continue
            d = sym.to_dict()
            d.pop("children")
            d["file"] = rel
            symbols.append(d)
            if len(symbols) >= limit:
                break
    files.sort(key=lambda f: (q not in f["name"].lower(), len(f["path"])))
    symbols.sort(key=lambda s: (not s["name"].lower().startswith(q), len(s["qualified_name"])))
    return {"files": files[:limit], "symbols": symbols[:limit]}
