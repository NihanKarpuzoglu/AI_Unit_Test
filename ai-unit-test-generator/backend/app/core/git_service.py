"""
File:    backend/app/core/git_service.py
Project: AI Unit Test Generator
Purpose: Thin wrapper around the ``git`` command line for the difference
         based option: branches, commits, changed files between two commits,
         file content at a commit and side-by-side diff rows. Also the
         repository facts (remote, branch, commit) stored with a saved result.
"""

from __future__ import annotations

import difflib
import re
import subprocess
import tarfile
from pathlib import Path

from .process import NO_WINDOW

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"  # git's well-known empty tree


class GitError(RuntimeError):
    """Raised when a git command fails."""


def _git(root: str | Path, *args: str, check: bool = True, binary: bool = False):
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=off", "-c", "safe.directory=*", "-C", str(root), *args],
        capture_output=True, timeout=120, **NO_WINDOW,
    )
    if check and proc.returncode != 0:
        raise GitError(proc.stderr.decode("utf-8", "replace").strip() or "git command failed")
    return proc.stdout if binary else proc.stdout.decode("utf-8", "replace")


def is_repo(root: str | Path) -> bool:
    """Requirement 12: the project directory itself contains ``.git``."""
    return (Path(root) / ".git").exists()


def branches(root: str) -> dict:
    out = _git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    names = [b for b in out.splitlines() if b.strip()]
    current = _git(root, "rev-parse", "--abbrev-ref", "HEAD", check=False).strip()
    if current == "HEAD" or not current:
        current = names[0] if names else ""
    return {"branches": names, "current": current}


def commits(root: str, branch: str, limit: int = 300) -> list[dict]:
    """Commits of a branch, newest first (first-parent history)."""
    fmt = "%H%x1f%h%x1f%an%x1f%ad%x1f%s%x1f%P"
    out = _git(root, "log", "--first-parent", f"--max-count={limit}", "--date=format:%Y-%m-%d %H:%M",
               f"--format={fmt}", branch, "--")
    result = []
    for line in out.splitlines():
        parts = line.split("\x1f")
        if len(parts) < 6:
            continue
        result.append({"hash": parts[0], "short": parts[1], "author": parts[2], "date": parts[3],
                       "subject": parts[4], "parents": parts[5].split()})
    return result


def resolve(root: str, rev: str) -> str:
    return _git(root, "rev-parse", "--verify", f"{rev}^{{commit}}").strip()


def resolve_base(root: str, target: str, base: str | None) -> str:
    """Requirement 35: with no base commit, diff against the previous commit."""
    if base:
        return resolve(root, base)
    parent = _git(root, "rev-parse", "--verify", "--quiet", f"{target}^", check=False).strip()
    return parent or EMPTY_TREE


def repo_facts(root: str | Path) -> dict:
    """Remote address, branch, HEAD commit and whether tracked files have
    uncommitted changes. Used by the results database; failures give ""."""
    def git(*args: str) -> str:
        try:
            return _git(root, *args, check=False).strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    remotes = git("remote").split()
    url = git("remote", "get-url", "origin" if "origin" in remotes else remotes[0]) if remotes else ""
    # An https address may carry a user name and token: never store those.
    url = re.sub(r"(?<=://)[^/@]*@", "", url)
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    return {"url": url, "name": re.split(r"[/:]", url.rstrip("/"))[-1].removesuffix(".git") if url else "",
            "branch": "" if branch == "HEAD" else branch, "commit": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


def is_ancestor(root: str, older: str, newer: str) -> bool:
    proc = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(root), "merge-base",
                           "--is-ancestor", older, newer], capture_output=True, timeout=120, **NO_WINDOW)
    return proc.returncode == 0


def changed_files(root: str, base: str, target: str) -> list[dict]:
    """Files that differ between base and target with line counts."""
    status_out = _git(root, "diff", "--name-status", "-M", "-z", base, target)
    parts = status_out.split("\0")
    files: list[dict] = []
    i = 0
    while i < len(parts) and parts[i]:
        code = parts[i]
        if code.startswith(("R", "C")):
            files.append({"status": code[0], "old_path": parts[i + 1], "path": parts[i + 2]})
            i += 3
        else:
            files.append({"status": code[0], "old_path": parts[i + 1], "path": parts[i + 1]})
            i += 2
    counts: dict[str, tuple[int, int]] = {}
    numstat = _git(root, "diff", "--numstat", "-M", "-z", base, target).split("\0")
    j = 0
    while j < len(numstat) and numstat[j]:
        add, dele, path = (numstat[j].split("\t") + ["", ""])[:3]
        if path == "":  # rename: the two paths follow as separate fields
            path = numstat[j + 2]
            j += 2
        counts[path] = (int(add) if add.isdigit() else 0, int(dele) if dele.isdigit() else 0)
        j += 1
    for f in files:
        f["additions"], f["deletions"] = counts.get(f["path"], (0, 0))
    return files


def show(root: str, rev: str, path: str) -> str | None:
    """File content at a commit, or None when it does not exist there."""
    if rev == EMPTY_TREE:
        return None
    proc = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(root), "show", f"{rev}:{path}"],
                          capture_output=True, timeout=60, **NO_WINDOW)
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", "replace")


def list_files(root: str, rev: str) -> list[str]:
    out = _git(root, "ls-tree", "-r", "--name-only", "-z", rev)
    return [p for p in out.split("\0") if p]


def export(root: str, rev: str, dest: Path) -> None:
    """Write a snapshot of a commit into ``dest`` (used to build the tests)."""
    dest.mkdir(parents=True, exist_ok=True)
    # Unpacked with Python's tarfile: no external tar is needed, and MSYS2's
    # GNU tar would read "C:\..." as a remote host.
    archive = subprocess.Popen(["git", "-c", "safe.directory=*", "-C", str(root), "archive",
                                "--format=tar", rev], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               **NO_WINDOW)
    try:
        with tarfile.open(fileobj=archive.stdout, mode="r|") as tar:
            _extract(tar, dest)
    except (tarfile.TarError, OSError) as exc:
        archive.kill()
        raise GitError(f"could not export commit {rev}: {exc}") from exc
    finally:
        archive.wait()
    if archive.returncode != 0:
        raise GitError("could not export commit " + rev)


def _extract(tar: tarfile.TarFile, dest: Path) -> None:
    """``extractall`` with the safe "data" filter where this Python has it
    (3.12, 3.11.4+, 3.10.12+); otherwise regular files and folders only,
    refusing paths that leave ``dest``."""
    if hasattr(tarfile, "data_filter"):
        tar.extractall(dest, filter="data")
        return
    base = dest.resolve()
    for member in tar:
        target = (base / member.name).resolve()
        if target != base and base not in target.parents:
            raise tarfile.TarError(f"unsafe path in archive: {member.name}")
        if member.isdir() or member.isfile():
            tar.extract(member, base)


def side_by_side(old: str | None, new: str | None) -> dict:
    """Aligned rows for the two-column diff view and the changed new lines."""
    a = (old or "").splitlines()
    b = (new or "").splitlines()
    rows: list[dict] = []
    changed_new: set[int] = set()
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                rows.append({"t": "eq", "ln": i1 + k + 1, "l": a[i1 + k], "rn": j1 + k + 1, "r": b[j1 + k]})
            continue
        span = max(i2 - i1, j2 - j1)
        for k in range(span):
            li, rj = i1 + k, j1 + k
            has_l, has_r = li < i2, rj < j2
            rows.append({
                "t": "chg" if has_l and has_r else ("del" if has_l else "add"),
                "ln": li + 1 if has_l else None, "l": a[li] if has_l else "",
                "rn": rj + 1 if has_r else None, "r": b[rj] if has_r else "",
            })
            if has_r:
                changed_new.add(rj + 1)
        if j1 == j2 and b:  # pure deletion: attribute it to the line that follows
            changed_new.add(min(j1 + 1, len(b)))
    return {"rows": rows, "changed_new_lines": sorted(changed_new)}
