"""
File:    backend/app/api/project.py
Project: AI Unit Test Generator
Purpose: Routes for opening a project, listing its files, viewing a file,
         listing its classes/functions and the search bar. (Folders are
         chosen with the native folder dialog of the desktop window.)
"""

from __future__ import annotations

from fastapi import APIRouter

from .. import config
from ..core import cpp_parser, git_service
from ..core.project import SourceView, is_source, search
from . import errors

router = APIRouter(prefix="/api", tags=["project"])


@router.get("/project/info")
def project_info(root: str):
    """Basic facts about the chosen project (requirement 12: .git check)."""
    with errors():
        view = SourceView(root)
        return {"root": str(view.root), "name": view.root.name, "has_git": git_service.is_repo(view.root),
                "default_test_dir": str(view.root / config.DEFAULT_TEST_SUBDIR),
                "file_count": len(view.files()), "source_count": len(view.source_files())}


@router.get("/project/tree")
def project_tree(root: str, commit: str = ""):
    with errors():
        return SourceView(root, commit or None).tree()


@router.get("/project/file")
def project_file(root: str, path: str, commit: str = ""):
    """Content of one file plus its symbol tree when it is a C/C++ source."""
    with errors():
        view = SourceView(root, commit or None)
        text = view.read(path)
        symbols = [s.to_dict() for s in view.symbols(path)] if is_source(path) and text is not None else []
        return {"path": path, "content": text, "binary": text is None, "source": is_source(path),
                "symbols": symbols}


@router.get("/project/symbols")
def project_symbols(root: str, path: str, commit: str = ""):
    with errors():
        return {"path": path, "symbols": [s.to_dict() for s in SourceView(root, commit or None).symbols(path)]}


@router.get("/project/search")
def project_search(root: str, q: str, commit: str = "", base: str = ""):
    """Search source files, classes and functions. With ``commit`` the
    search is limited to what changed between base and that commit."""
    with errors():
        if not commit:
            return search(SourceView(root), q)
        view = SourceView(root, commit)
        base_rev = git_service.resolve_base(str(view.root), commit, base or None)
        restrict: dict[str, set[int] | None] = {}
        for f in git_service.changed_files(str(view.root), base_rev, commit):
            if f["status"] == "D" or not is_source(f["path"]):
                continue
            diff = git_service.side_by_side(git_service.show(str(view.root), base_rev, f["old_path"]),
                                            view.read(f["path"]))
            restrict[f["path"]] = set(diff["changed_new_lines"])
        return search(view, q, restrict)


@router.get("/project/all-symbols")
def project_all_symbols(root: str):
    """Flat list of every class and function (used by the Symbols tab)."""
    with errors():
        view = SourceView(root)
        out = []
        for rel, symbols in view.index().items():
            if symbols:
                out.append({"file": rel, "symbols": [s.to_dict() for s in symbols]})
            if len(out) > 5000:
                break
        return {"files": out, "count": sum(len(cpp_parser.flatten(view.symbols(f["file"]))) for f in out)}
