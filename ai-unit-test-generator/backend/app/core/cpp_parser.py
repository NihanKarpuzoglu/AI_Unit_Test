"""
File:    backend/app/core/cpp_parser.py
Project: AI Unit Test Generator
Purpose: Finds namespaces, classes/structs and functions in C and C++ source
         text. It uses the tree-sitter C++ grammar, which works on a single
         file without compiler flags or include paths, so it also handles
         old commits and files that do not compile.

Main entry points
-----------------
parse_symbols(text)   -> list of top-level Symbol trees for one file.
flatten(symbols)      -> every Symbol in the trees, depth first.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import tree_sitter_cpp
from tree_sitter import Language, Node, Parser

_LANGUAGE = Language(tree_sitter_cpp.language())

_CLASS_NODES = {"class_specifier", "struct_specifier", "union_specifier"}
# Nodes that only wrap other declarations; we look straight through them.
_TRANSPARENT = {
    "preproc_ifdef", "preproc_if", "preproc_else", "preproc_elif",
    "preproc_elifdef", "linkage_specification", "declaration_list",
    "field_declaration_list", "export_declaration",
}


@dataclass
class Symbol:
    """One namespace, class or function found in a file."""

    kind: str                 # "namespace" | "class" | "function"
    name: str                 # short name, e.g. "C"
    qualified_name: str       # full name, e.g. "A::B::C"
    start_line: int           # 1-based, inclusive
    end_line: int             # 1-based, inclusive
    signature: str = ""       # parameter list text for functions, e.g. "(int x)"
    is_definition: bool = True
    params: list[dict] = field(default_factory=list)   # [{"type": .., "name": ..}]
    return_type: str = ""
    is_static: bool = False
    is_virtual: bool = False
    is_pure: bool = False
    access: str = ""          # "public" | "protected" | "private" | ""
    children: list["Symbol"] = field(default_factory=list)

    @property
    def display(self) -> str:
        """Label used in the GUI: A::B for classes, A::B::C() for functions."""
        return f"{self.qualified_name}()" if self.kind == "function" else self.qualified_name

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "name": self.name,
            "qualified_name": self.qualified_name,
            "display": self.display,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "signature": self.signature,
            "is_definition": self.is_definition,
            "access": self.access,
            "children": [c.to_dict() for c in self.children],
        }


def _text(node: Node | None) -> str:
    return node.text.decode("utf-8", "replace") if node is not None and node.text else ""


def _squash(text: str) -> str:
    return " ".join(text.split())


def _find_function_declarator(node: Node | None) -> Node | None:
    """Walk through pointer/reference wrappers down to the function declarator."""
    depth = 0
    while node is not None and depth < 8:
        if node.type == "function_declarator":
            return node
        if node.type in ("pointer_declarator", "reference_declarator", "attributed_declarator"):
            nxt = node.child_by_field_name("declarator")
            if nxt is None:
                nxt = next((c for c in node.named_children), None)
            node = nxt
            depth += 1
            continue
        return None
    return None


def _params(parameters: Node | None) -> list[dict]:
    out: list[dict] = []
    if parameters is None:
        return out
    for p in parameters.named_children:
        if p.type not in ("parameter_declaration", "optional_parameter_declaration",
                          "variadic_parameter_declaration"):
            continue
        decl = p.child_by_field_name("declarator")
        full = _text(p)
        default = p.child_by_field_name("default_value")
        if default is not None:
            full = full[: default.start_byte - p.start_byte].rstrip().rstrip("=").rstrip()
        name = ""
        ptype = full
        if decl is not None:
            # The identifier is the innermost node of the declarator.
            ident = decl
            for _ in range(8):
                if ident.type == "identifier" or not ident.named_child_count:
                    break
                ident = ident.child_by_field_name("declarator") or ident.named_children[-1]
            if ident.type == "identifier":
                name = _text(ident)
                ptype = full[: ident.start_byte - p.start_byte] + full[ident.end_byte - p.start_byte:]
        out.append({"type": _squash(ptype), "name": name,
                    "variadic": p.type == "variadic_parameter_declaration"})
    return out


class _Walker:
    @staticmethod
    def _qualify(scope: str, name: str) -> str:
        return f"{scope}::{name}" if scope else name

    def _function(self, node: Node, outer: Node, scope: str, is_def: bool,
                  access: str, in_class: bool) -> Symbol | None:
        fdecl = _find_function_declarator(node.child_by_field_name("declarator"))
        if fdecl is None:
            return None
        name_node = fdecl.child_by_field_name("declarator")
        name = _squash(_text(name_node))
        if not name or name_node is None:
            return None
        if name_node.type in ("parenthesized_declarator", "pointer_declarator"):
            return None  # function pointer variable, not a function
        params_node = fdecl.child_by_field_name("parameters")
        whole = _text(node)
        head = whole[: max(0, fdecl.start_byte - node.start_byte)].split()
        tail = _squash(whole[fdecl.end_byte - node.start_byte:])
        return Symbol(
            kind="function",
            name=name.split("::")[-1],
            qualified_name=self._qualify(scope, name),
            start_line=outer.start_point[0] + 1,
            end_line=outer.end_point[0] + 1,
            signature=_squash(_text(params_node)) or "()",
            is_definition=is_def,
            params=_params(params_node),
            return_type=_squash(_text(node.child_by_field_name("type"))),
            is_static="static" in head,
            is_virtual="virtual" in head,
            is_pure=(not is_def) and tail.replace(" ", "").startswith("=0"),
            access=access if in_class else "",
        )

    def walk(self, node: Node, scope: str, out: list[Symbol], in_class: bool = False,
             default_access: str = "", outer: Node | None = None) -> None:
        access = default_access
        for child in node.named_children:
            t = child.type
            wrap = outer if outer is not None else child

            if t == "access_specifier":
                access = _text(child).rstrip(":").strip()
            elif t in _TRANSPARENT:
                self.walk(child, scope, out, in_class, access)
            elif t == "template_declaration":
                # Keep the template header inside the reported line range.
                self.walk(child, scope, out, in_class, access, outer=wrap)
            elif t == "namespace_definition":
                name = _squash(_text(child.child_by_field_name("name"))) or "(anonymous)"
                sym = Symbol("namespace", name, self._qualify(scope, name),
                             child.start_point[0] + 1, child.end_point[0] + 1)
                body = child.child_by_field_name("body")
                if body is not None:
                    self.walk(body, sym.qualified_name, sym.children)
                out.append(sym)
            elif t in _CLASS_NODES:
                self._class(child, wrap, scope, out, access)
            elif t == "function_definition":
                sym = self._function(child, wrap, scope, True, access, in_class)
                if sym is not None:
                    out.append(sym)
            elif t in ("declaration", "field_declaration", "type_definition"):
                type_node = child.child_by_field_name("type")
                if type_node is not None and type_node.type in _CLASS_NODES \
                        and type_node.child_by_field_name("body") is not None:
                    alias = ""
                    if t == "type_definition":
                        alias = _squash(_text(child.child_by_field_name("declarator")))
                    self._class(type_node, wrap, scope, out, access, alias)
                elif t != "type_definition":
                    sym = self._function(child, wrap, scope, False, access, in_class)
                    if sym is not None:
                        out.append(sym)

    def _class(self, node: Node, outer: Node, scope: str, out: list[Symbol],
               access: str, alias: str = "") -> None:
        body = node.child_by_field_name("body")
        if body is None:
            return  # forward declaration
        name = _squash(_text(node.child_by_field_name("name"))) or alias
        if not name:
            return
        sym = Symbol("class", name.split("::")[-1], self._qualify(scope, name),
                     outer.start_point[0] + 1, outer.end_point[0] + 1, access=access)
        default = "private" if node.type == "class_specifier" else "public"
        self.walk(body, sym.qualified_name, sym.children, in_class=True, default_access=default)
        out.append(sym)


def parse_symbols(text: str) -> list[Symbol]:
    """Return the symbol trees (namespaces > classes > functions) of one file."""
    parser = Parser(_LANGUAGE)
    tree = parser.parse(text.encode("utf-8", "replace"))
    result: list[Symbol] = []
    _Walker().walk(tree.root_node, "", result)
    return result


def flatten(symbols: Iterable[Symbol]) -> list[Symbol]:
    """All symbols of the given trees in depth-first order."""
    out: list[Symbol] = []
    stack = list(reversed(list(symbols)))
    while stack:
        s = stack.pop()
        out.append(s)
        stack.extend(reversed(s.children))
    return out


def has_main(text: str) -> bool:
    """True when the file defines a program entry point ``main``."""
    if "main" not in text:
        return False
    return any(s.kind == "function" and s.is_definition and s.qualified_name == "main"
               for s in flatten(parse_symbols(text)))
