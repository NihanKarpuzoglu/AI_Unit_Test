"""
File:    backend/app/config.py
Project: AI Unit Test Generator
Purpose: Central place for runtime settings. Every value can be overridden
         with an environment variable.

Environment variables
---------------------
AIUTG_DATA_DIR      Where job workspaces and caches are kept
                    (default %LOCALAPPDATA%/AIUnitTestGenerator on Windows,
                    ~/.aiutg elsewhere).
AIUTG_GTEST_ROOT    Prefix of an existing GoogleTest install (include/, lib/).
AIUTG_CXX / AIUTG_CC / AIUTG_GCOV
                    Default C++ compiler, C compiler and gcov program
                    (default g++ / gcc / gcov).
AIUTG_RESULTS_DB    SQLite file of the results database, where runs saved
                    from the preview page are kept (default results.db in
                    the data folder).
"""

from __future__ import annotations

import os
from pathlib import Path


def _default_data_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if os.name == "nt" and local:
        return Path(local) / "AIUnitTestGenerator"
    return Path.home() / ".aiutg"


DATA_DIR = Path(os.environ.get("AIUTG_DATA_DIR", "") or _default_data_dir()).expanduser()
JOBS_DIR = DATA_DIR / "jobs"
CACHE_DIR = DATA_DIR / "cache"
# Runs saved with "Save result to database" on the preview page.
RESULTS_DB = Path(os.environ.get("AIUTG_RESULTS_DB", "") or DATA_DIR / "results.db").expanduser()

GTEST_ROOT = os.environ.get("AIUTG_GTEST_ROOT", "")
GTEST_VERSION = "1.17.0"
GTEST_URL = (
    "https://github.com/google/googletest/releases/download/"
    f"v{GTEST_VERSION}/googletest-{GTEST_VERSION}.tar.gz"
)

DEFAULT_CXX = os.environ.get("AIUTG_CXX", "g++")
DEFAULT_CC = os.environ.get("AIUTG_CC", "gcc")
DEFAULT_GCOV = os.environ.get("AIUTG_GCOV", "gcov")

# Goals used when the user leaves the fields empty (requirements 15 and 16).
DEFAULT_PASS_GOAL = 100.0
DEFAULT_COVERAGE_GOAL = 85.0
DEFAULT_MAX_ROUNDS = 5

# File handling limits.
SOURCE_EXTENSIONS = (".cpp", ".hpp", ".c", ".h")
IMPL_EXTENSIONS = (".cpp", ".c")
MAX_VIEW_BYTES = 2_000_000
MAX_PARSE_BYTES = 1_500_000
MAX_TREE_ENTRIES = 20_000
IGNORED_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "__pycache__", ".venv", "venv",
    ".idea", ".vscode", "build", "cmake-build-debug", "cmake-build-release",
    "out", "bin", "obj", ".cache", "bazel-bin", "bazel-out", "_deps",
}

# Default folder (inside the project) where confirmed tests are written.
DEFAULT_TEST_SUBDIR = "tests/ai_generated"


def ensure_dirs() -> None:
    """Create the data folders on first start."""
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
