"""
File:    backend/app/core/targets.py
Project: AI Unit Test Generator
Purpose: Model of the "target list for unit tests". Turns each target (a
         source file, a class or a function) into the source line regions
         it stands for, so pass/fail and coverage can be taken over the
         target list (requirement 17), and groups targets into test files.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath

from . import cpp_parser
from .cpp_parser import Symbol
from .project import SourceView


@dataclass
class Target:
    kind: str                 # "file" | "class" | "function"
    file: str                 # path relative to the project root
    name: str = ""            # qualified name for class/function targets
    start_line: int = 0
    end_line: int = 0

    @property
    def label(self) -> str:
        if self.kind == "file":
            return self.file
        return f"{self.name}()" if self.kind == "function" else self.name

    @classmethod
    def from_dict(cls, d: dict) -> "Target":
        return cls(kind=d.get("kind", "file"), file=d.get("file", ""), name=d.get("name", "") or "",
                   start_line=int(d.get("start_line") or 0), end_line=int(d.get("end_line") or 0))

    def to_dict(self) -> dict:
        return {"kind": self.kind, "file": self.file, "name": self.name, "label": self.label,
                "start_line": self.start_line, "end_line": self.end_line}


@dataclass
class ResolvedTarget:
    target: Target
    regions: list[tuple[str, int, int]] = field(default_factory=list)  # (file, first, last)

    def files(self) -> list[str]:
        seen: list[str] = []
        for f, _, _ in self.regions:
            if f not in seen:
                seen.append(f)
        return seen


class _DefinitionIndex:
    """Function definitions of the whole project by qualified name."""

    def __init__(self, view: SourceView) -> None:
        self.by_name: dict[str, list[tuple[str, Symbol]]] = {}
        for rel, symbols in view.index().items():
            for s in cpp_parser.flatten(symbols):
                if s.kind == "function" and s.is_definition:
                    self.by_name.setdefault(s.qualified_name, []).append((rel, s))

    def definitions(self, qualified_name: str) -> list[tuple[str, Symbol]]:
        return self.by_name.get(qualified_name, [])

    def members(self, class_name: str) -> list[tuple[str, Symbol]]:
        prefix = class_name + "::"
        out: list[tuple[str, Symbol]] = []
        for name, items in self.by_name.items():
            if name.startswith(prefix):
                out.extend(items)
        return out


def _find_symbol(symbols: list[Symbol], target: Target) -> Symbol | None:
    best = None
    for s in cpp_parser.flatten(symbols):
        if s.kind != target.kind or s.qualified_name != target.name:
            continue
        if s.start_line == target.start_line:
            return s
        best = best or s
    return best


def resolve(view: SourceView, targets: list[Target]) -> list[ResolvedTarget]:
    """Work out which source lines every target covers.

    A declaration in a header also brings in the matching definitions from
    other files, and a class brings in its out-of-line member functions.
    """
    index = _DefinitionIndex(view)
    resolved: list[ResolvedTarget] = []
    for t in targets:
        regions: list[tuple[str, int, int]] = []

        def add(file: str, a: int, b: int) -> None:
            if (file, a, b) not in regions:
                regions.append((file, a, b))

        symbols = view.symbols(t.file)
        if t.kind == "file":
            add(t.file, 1, 10**9)
            for s in cpp_parser.flatten(symbols):
                if s.kind == "function" and not s.is_definition:
                    for f, d in index.definitions(s.qualified_name):
                        add(f, d.start_line, d.end_line)
        else:
            sym = _find_symbol(symbols, t)
            start = sym.start_line if sym else t.start_line
            end = sym.end_line if sym else t.end_line
            if start and end:
                add(t.file, start, end)
            if t.kind == "class":
                for f, d in index.members(t.name):
                    add(f, d.start_line, d.end_line)
            elif sym is None or not sym.is_definition:
                for f, d in index.definitions(t.name):
                    add(f, d.start_line, d.end_line)
        resolved.append(ResolvedTarget(t, regions))
    return resolved


def group_into_test_files(resolved: list[ResolvedTarget]) -> dict[str, list[ResolvedTarget]]:
    """One generated test file per source unit: foo.hpp + foo.cpp -> test_foo.cpp."""
    by_stem: dict[str, list[ResolvedTarget]] = {}
    dirs: dict[str, set[str]] = {}
    for r in resolved:
        p = PurePosixPath(r.target.file)
        by_stem.setdefault(p.stem, []).append(r)
        dirs.setdefault(p.stem, set()).add(p.parent.name)
    groups: dict[str, list[ResolvedTarget]] = {}
    for stem, items in by_stem.items():
        safe = "".join(c if c.isalnum() or c == "_" else "_" for c in stem)
        groups[f"test_{safe}.cpp"] = items
    return groups
