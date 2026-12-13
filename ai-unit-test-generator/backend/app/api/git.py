"""
File:    backend/app/api/git.py
Project: AI Unit Test Generator
Purpose: Routes of the difference based option: branches, commits, files
         that differ between base and target commit, changed classes and
         functions, and the side-by-side diff of one file.
"""

from __future__ import annotations

from fastapi import APIRouter

from ..core import cpp_parser, git_service
from ..core.project import SourceView, is_source, is_test_path, is_test_text
from . import errors

router = APIRouter(prefix="/api/git", tags=["git"])


@router.get("/branches")
def branches(root: str):
    with errors():
        view = SourceView(root)
        if not git_service.is_repo(view.root):
            raise ValueError("This project has no .git folder")
        return git_service.branches(str(view.root))


@router.get("/commits")
def commits(root: str, branch: str, limit: int = 300):
    with errors():
        return {"commits": git_service.commits(str(SourceView(root).root), branch, min(limit, 2000))}


def _mark_changed(symbols: list[cpp_parser.Symbol], changed: set[int]) -> list[dict]:
    """Keep only symbols touched by the diff (requirement 42)."""
    out = []
    for s in symbols:
        kids = _mark_changed(s.children, changed)
        touched = any(s.start_line <= n <= s.end_line for n in changed)
        if s.kind == "namespace":
            out.extend(kids)
        elif touched:
            d = s.to_dict()
            d["children"] = kids
            out.append(d)
    return out


@router.get("/diff")
def diff(root: str, target: str, base: str = ""):
    """Files that differ between base and target and their changed symbols."""
    with errors():
        repo = str(SourceView(root).root)
        target_rev = git_service.resolve(repo, target)
        if base:
            base_rev = git_service.resolve(repo, base)
            if not git_service.is_ancestor(repo, base_rev, target_rev) or base_rev == target_rev:
                raise ValueError("The base commit must be an older commit of the same branch")
        else:
            base_rev = git_service.resolve_base(repo, target_rev, None)
        view = SourceView(root, target_rev)
        files = git_service.changed_files(repo, base_rev, target_rev)
        for f in files:
            f["source"] = is_source(f["path"])
            f["test"] = False
            f["symbols"] = []
            if f["source"] and f["status"] != "D":
                text = view.read(f["path"])
                f["test"] = is_test_path(f["path"]) or (text is not None and is_test_text(text))
                rows = git_service.side_by_side(git_service.show(repo, base_rev, f["old_path"]), text)
                f["symbols"] = _mark_changed(view.symbols(f["path"]), set(rows["changed_new_lines"]))
        return {"base": base_rev, "target": target_rev, "base_is_default": not base,
                "base_is_empty": base_rev == git_service.EMPTY_TREE, "files": files}


@router.get("/filediff")
def filediff(root: str, target: str, path: str, base: str = "", old_path: str = ""):
    """Side-by-side rows: left = base commit, right = target commit."""
    with errors():
        repo = str(SourceView(root).root)
        target_rev = git_service.resolve(repo, target)
        base_rev = git_service.resolve_base(repo, target_rev, base or None)
        old = git_service.show(repo, base_rev, old_path or path)
        new = git_service.show(repo, target_rev, path)
        result = git_service.side_by_side(old, new)
        result.update(path=path, old_exists=old is not None, new_exists=new is not None)
        return result
