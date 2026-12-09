"""
File:    backend/app/core/gtest_setup.py
Project: AI Unit Test Generator
Purpose: Makes sure GoogleTest/GoogleMock are available for building the
         generated tests. Order of preference:
           1. AIUTG_GTEST_ROOT (an existing install prefix),
           2. a system install (e.g. Debian/Ubuntu ``libgtest-dev libgmock-dev``),
           3. a private copy that is downloaded once and compiled with the
              configured C++ compiler into the tool's cache folder.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import tarfile
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .. import config
from .git_service import _extract
from .process import NO_WINDOW

_lock = threading.Lock()

# Folders GCC already searches by default. Passing one again with -I/-isystem
# reorders the search path and breaks libstdc++'s `#include_next <stdlib.h>`
# ("fatal error: stdlib.h: No such file or directory"), so they are skipped.
_DEFAULT_INCLUDE_DIRS = {"/usr/include", "/usr/local/include", "/mingw64/include", "/ucrt64/include"}


@dataclass
class GTest:
    include_dirs: list[str]
    lib_dirs: list[str]
    source: str  # "env" | "system" | "cache"

    def compile_flags(self) -> list[str]:
        # The compiler's own <prefix>/include (e.g. C:/msys64/ucrt64/include) is a default folder too.
        own = {_norm(p / "include") for p in _compiler_prefixes()}
        return [f"-isystem{d}" for d in self.include_dirs
                if Path(d).as_posix().rstrip("/") not in _DEFAULT_INCLUDE_DIRS and _norm(Path(d)) not in own]

    def link_flags(self) -> list[str]:
        return [f"-L{d}" for d in self.lib_dirs] + ["-lgmock", "-lgtest_main", "-lgtest", "-pthread"]


def _from_prefix(prefix: Path, source: str) -> GTest | None:
    inc = prefix / "include"
    if not (inc / "gtest" / "gtest.h").is_file() or not (inc / "gmock" / "gmock.h").is_file():
        return None
    for lib in [prefix / "lib", prefix / "lib64", *sorted(prefix.glob("lib/*-linux-gnu*"))]:
        if any(lib.glob("libgtest.*")) and any(lib.glob("libgtest_main.*")) and any(lib.glob("libgmock.*")):
            return GTest([str(inc)], [str(lib)], source)
    return None


def _cache_prefix(cxx: str) -> Path:
    tag = "".join(c if c.isalnum() else "_" for c in Path(cxx).name)
    return config.CACHE_DIR / f"googletest-{config.GTEST_VERSION}-{tag}"


def _norm(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def _compiler_prefixes() -> list[Path]:
    """Install prefix of the C++ compiler, e.g. C:/msys64/ucrt64 for
    C:/msys64/ucrt64/bin/g++.exe: MSYS2's GoogleTest package
    (pacman -S mingw-w64-ucrt-x86_64-gtest) lives there."""
    exe = shutil.which(config.DEFAULT_CXX)
    return [Path(exe).resolve().parent.parent] if exe else []


def find() -> GTest | None:
    """Locate GoogleTest without downloading anything."""
    if config.GTEST_ROOT:
        found = _from_prefix(Path(config.GTEST_ROOT), "env")
        if found:
            return found
    for prefix in (*_compiler_prefixes(), Path("/usr"), Path("/usr/local"), Path("/opt/homebrew")):
        found = _from_prefix(prefix, "system")
        if found:
            return found
    return _from_prefix(_cache_prefix(config.DEFAULT_CXX), "cache")


def ensure(cxx: str | None = None, log=lambda msg: None) -> GTest:
    """Return a usable GoogleTest, building a private copy if necessary."""
    cxx = cxx or config.DEFAULT_CXX
    with _lock:
        found = find() or _from_prefix(_cache_prefix(cxx), "cache")
        if found:
            return found
        prefix = _cache_prefix(cxx)
        work = prefix.with_name(prefix.name + "-build")
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        log(f"GoogleTest not found on this machine - downloading version {config.GTEST_VERSION} (one time)")
        try:
            with urllib.request.urlopen(config.GTEST_URL, timeout=120) as resp:
                data = resp.read()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                "GoogleTest is not installed and could not be downloaded "
                f"({exc}). Install it (e.g. 'sudo apt install libgtest-dev libgmock-dev') "
                "or set AIUTG_GTEST_ROOT.") from exc
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            _extract(tar, work)
        src = next(work.glob("googletest-*"))
        gt, gm = src / "googletest", src / "googlemock"
        inc = [f"-I{gt / 'include'}", f"-I{gt}", f"-I{gm / 'include'}", f"-I{gm}"]
        log("Compiling GoogleTest (one time)")
        libs = {"libgtest.a": gt / "src" / "gtest-all.cc", "libgtest_main.a": gt / "src" / "gtest_main.cc",
                "libgmock.a": gm / "src" / "gmock-all.cc"}
        (work / "lib").mkdir()
        for lib, cc in libs.items():
            obj = work / (lib + ".o")
            for cmd in ([cxx, "-std=c++17", "-O1", "-pthread", *inc, "-c", str(cc), "-o", str(obj)],
                        ["ar", "rcs", str(work / "lib" / lib), str(obj)]):
                proc = subprocess.run(cmd, capture_output=True, text=True, **NO_WINDOW)
                if proc.returncode != 0:
                    raise RuntimeError("Building GoogleTest failed:\n" + proc.stderr[-2000:])
        shutil.rmtree(prefix, ignore_errors=True)
        (prefix / "include").mkdir(parents=True)
        shutil.copytree(gt / "include" / "gtest", prefix / "include" / "gtest")
        shutil.copytree(gm / "include" / "gmock", prefix / "include" / "gmock")
        shutil.copytree(work / "lib", prefix / "lib")
        shutil.rmtree(work, ignore_errors=True)
        result = _from_prefix(prefix, "cache")
        if result is None:
            raise RuntimeError("GoogleTest build finished but the libraries were not found")
        return result
