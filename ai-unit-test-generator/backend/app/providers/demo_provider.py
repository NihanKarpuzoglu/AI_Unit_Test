"""
File:    backend/app/providers/demo_provider.py
Project: AI Unit Test Generator
Purpose: "Offline demo" model. It is NOT an AI: it writes simple GoogleTest
         smoke tests from the function signatures so the whole tool can be
         tried (and tested automatically) without an API key or network.
         The tests call each public function with a few sample values and
         only check that it runs; a real AI model writes real assertions.

         On repair rounds it removes the tests that failed to compile,
         failed or crashed.
"""

from __future__ import annotations

import re

from ..core import cpp_parser
from ..core.cpp_parser import Symbol
from .base import AIProvider, GenerationRequest, ModelInfo

_INT = {"int", "long", "short", "long long", "signed", "int8_t", "int16_t", "int32_t", "int64_t",
        "std::int8_t", "std::int16_t", "std::int32_t", "std::int64_t", "ssize_t", "ptrdiff_t",
        "std::ptrdiff_t", "signed char", "long int", "short int"}
_UINT = {"unsigned", "unsigned int", "unsigned long", "unsigned short", "unsigned long long", "size_t",
         "std::size_t", "uint8_t", "uint16_t", "uint32_t", "uint64_t", "std::uint8_t", "std::uint16_t",
         "std::uint32_t", "std::uint64_t", "unsigned char"}
_FLOAT = {"float", "double", "long double"}
_STRING = {"std::string", "string", "std::string_view", "string_view"}
_VALUES = {
    "int": ["0", "1", "-1", "7", "100", "12"],
    "uint": ["0", "1", "2", "7", "100", "12"],
    "float": ["0.0", "1.5", "-2.5", "10.0", "150.0", "50.0"],
    "bool": ["false", "true"],
    "char": ["'a'", "','", "' '", "'Z'", "'0'", "'b'"],
    "string": ['""', '"hello"', '"  padded text  "', '"a,b,c"', '"Hello World"', '"he"'],
}
_VARIANTS = 6


def _base_type(ptype: str) -> tuple[str, bool, bool]:
    """(type without const/&, is non-const lvalue reference, is pointer)."""
    t = ptype.strip()
    is_const = bool(re.search(r"\bconst\b", t))
    is_ref = t.endswith("&") and not t.endswith("&&")
    is_ptr = "*" in t
    t = re.sub(r"\b(const|volatile|struct|class|enum)\b", "", t).replace("&", "").strip()
    return " ".join(t.split()), (is_ref and not is_const), is_ptr


class _Synth:
    """Creates C++ expressions with sample values for parameter types."""

    def __init__(self, classes: dict[str, dict]) -> None:
        self.classes = classes  # qualified name -> {"ctors": [...], "abstract": bool, "has_ctor": bool}

    def find_class(self, name: str, scope: str) -> str | None:
        parts = scope.split("::") if scope else []
        for i in range(len(parts), -1, -1):
            cand = "::".join(parts[:i] + [name])
            if cand in self.classes:
                return cand
        return None

    def value(self, ptype: str, variant: int, scope: str, depth: int = 0) -> tuple[str, str] | None:
        """(declaration type, initializer expression) or None if unsupported."""
        base, _, is_ptr = _base_type(ptype)
        if is_ptr:
            if base.replace(" ", "") == "char*" and "const" in ptype:
                return "const char*", _VALUES["string"][variant % 6]
            return None
        kind = ("int" if base in _INT else "uint" if base in _UINT else "float" if base in _FLOAT
                else "bool" if base == "bool" else "char" if base == "char"
                else "string" if base in _STRING else "")
        if kind:
            vals = _VALUES[kind]
            decl = "std::string" if base in ("std::string_view", "string_view", "string") else base
            return decl, vals[variant % len(vals)]
        m = re.fullmatch(r"(?:std::)?vector\s*<\s*(.+)\s*>", base)
        if m and depth < 2:
            items = [self.value(m.group(1), variant + k, scope, depth + 1) for k in range(variant % 4)]
            if any(i is None for i in items):
                return None
            return f"std::vector<{m.group(1)}>", "{" + ", ".join(i[1] for i in items) + "}"  # type: ignore[index]
        cls = self.find_class(base, scope)
        if cls and depth < 2:
            ctor = self.construct(cls, variant, depth + 1)
            if ctor is not None:
                return cls, ctor
        return None

    def construct(self, cls: str, variant: int, depth: int = 0) -> str | None:
        """Constructor expression such as ``bank::Account{"hello", 1.5}``."""
        info = self.classes[cls]
        if info["abstract"]:
            return None
        if not info["has_ctor"]:
            return f"{cls}{{}}"
        for params in sorted(info["ctors"], key=len):
            args = [self.value(p["type"], variant + i, cls, depth) for i, p in enumerate(params)]
            if all(a is not None for a in args):
                return f"{cls}(" + ", ".join(a[1] for a in args) + ")" if args else f"{cls}{{}}"  # type: ignore[index]
        return None


def _collect(sources: dict[str, str]) -> tuple[dict[str, dict], list[dict]]:
    """Classes and callable public functions found in the given sources."""
    classes: dict[str, dict] = {}
    functions: dict[tuple, dict] = {}

    def visit(symbols: list[Symbol], file: str, parent: Symbol | None, hidden: bool) -> None:
        for s in symbols:
            if s.kind == "namespace":
                visit(s.children, file, None, hidden or s.name == "(anonymous)")
            elif s.kind == "class":
                info = classes.setdefault(s.qualified_name, {"ctors": [], "abstract": False,
                                                              "has_ctor": False, "file": file})
                for c in s.children:
                    if c.kind == "function" and c.name == s.name:
                        info["has_ctor"] = True
                        if c.access == "public":
                            info["ctors"].append(c.params)
                    if c.kind == "function" and c.is_pure:
                        info["abstract"] = True
                visit(s.children, file, s, hidden or s.access in ("private", "protected"))
            elif s.kind == "function":
                in_class = parent is not None
                if hidden or s.name.startswith(("operator", "~")) or "<" in s.qualified_name:
                    continue
                if in_class and (s.access != "public" or s.name == parent.name):
                    continue
                is_member_def = (not in_class) and s.is_definition and \
                    "::".join(s.qualified_name.split("::")[:-1]) in classes
                if is_member_def:
                    continue  # already known from the class body
                if not in_class and s.is_static and file.lower().endswith((".c", ".cpp")):
                    continue  # file-local function
                key = (s.qualified_name, s.signature.replace(" ", ""))
                entry = functions.get(key)
                if entry is None or (in_class and not entry["class"]):
                    functions[key] = {"sym": s, "file": file, "class": parent.qualified_name if in_class else ""}

    # Headers first so that class bodies are known before .cpp definitions.
    for file in sorted(sources, key=lambda f: (not f.lower().endswith((".h", ".hpp")), f)):
        visit(cpp_parser.parse_symbols(sources[file]), file, None, False)
    # Out-of-line definitions of members (A::B::f in a .cpp) are not free functions.
    result = [f for f in functions.values()
              if f["class"] or "::".join(f["sym"].qualified_name.split("::")[:-1]) not in classes]
    return classes, result


def _wanted(func: dict, targets: list[dict]) -> bool:
    sym: Symbol = func["sym"]
    stem = func["file"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
    for t in targets:
        if t["kind"] == "file" and t["file"].rsplit("/", 1)[-1].rsplit(".", 1)[0] == stem:
            return True
        if t["kind"] == "class" and (func["class"] == t["name"] or sym.qualified_name.startswith(t["name"] + "::")):
            return True
        if t["kind"] == "function" and sym.qualified_name == t["name"]:
            return True
    return False


def _ident(text: str) -> str:
    return re.sub(r"\W+", "_", text).strip("_") or "X"


def _generate(context: dict) -> str:
    sources: dict[str, str] = context.get("sources", {})
    targets: list[dict] = context.get("targets", [])
    classes, functions = _collect(sources)
    synth = _Synth(classes)
    suite_prefix = _ident(context.get("test_file", "test").rsplit(".", 1)[0]).replace("test_", "", 1).title()

    lines = ["// Unit tests written by the OFFLINE DEMO model of the AI Unit Test Generator.",
             "// These are smoke tests: they call each function with sample values and only",
             "// check that it runs. Choose a real AI model to get meaningful assertions.",
             "", "#include <gtest/gtest.h>", "", "#include <exception>", "#include <string>",
             "#include <vector>", ""]
    c_headers = set(context.get("c_headers", []))
    for header in context.get("headers", []):
        if header in c_headers:
            lines += ['extern "C" {', f'#include "{header}"', "}"]
        else:
            lines.append(f'#include "{header}"')
    lines.append("")

    count = 0
    for func in sorted(functions, key=lambda f: (f["file"], f["sym"].start_line)):
        if not _wanted(func, targets):
            continue
        sym: Symbol = func["sym"]
        scope = func["class"] or "::".join(sym.qualified_name.split("::")[:-1])
        if any(p.get("variadic") for p in sym.params):
            continue
        variants = _VARIANTS if sym.params or func["class"] else 1
        for v in range(variants):
            body: list[str] = []
            call_target = sym.qualified_name
            if func["class"] and not sym.is_static:
                ctor = synth.construct(func["class"], v)
                if ctor is None:
                    break
                body.append(f"    {func['class']} object = {ctor};" if not ctor.endswith("{}")
                            else f"    {func['class']} object{{}};")
                call_target = f"object.{sym.name}"
            args: list[str] = []
            ok = True
            for i, p in enumerate(sym.params):
                val = synth.value(p["type"], v + i, scope)
                if val is None:
                    ok = False
                    break
                body.append(f"    {val[0]} arg{i} = {val[1]};")
                args.append(f"arg{i}")
            if not ok:
                break
            call = f"{call_target}({', '.join(args)})"
            is_void = sym.return_type.replace("static", "").replace("virtual", "").strip() in ("void", "")
            body.append(f"    {call};" if is_void else f"    auto result = {call};\n    (void)result;")
            name = _ident(sym.qualified_name.split("::")[-1])
            suite = f"{suite_prefix}_{_ident(func['class'].split('::')[-1])}" if func["class"] else suite_prefix
            lines.append(f"// Target: {sym.qualified_name}{sym.signature}")
            lines.append(f"TEST({suite}, {name}_L{sym.start_line}_Case{v + 1}) {{")
            lines.append("  try {")
            lines += body
            lines.append("  } catch (const std::exception&) {")
            lines.append("    // An exception for these sample values is acceptable for a smoke test.")
            lines.append("  }")
            lines.append("  SUCCEED();")
            lines.append("}")
            lines.append("")
            count += 1
    if count == 0:
        lines += ["// The demo model found no public function it can call for these targets.",
                  f"TEST({suite_prefix}, NothingToTest) {{", "  SUCCEED();", "}", ""]
    return "\n".join(lines)


def _repair(context: dict) -> str:
    """Drop TEST blocks that did not compile, failed or crashed."""
    code: str = context.get("previous_code", "")
    feedback: dict = context.get("feedback", {})
    lines = code.split("\n")
    bad_lines = {int(m) for m in re.findall(r"^[^\s:]+\.cpp:(\d+):\d+: (?:fatal )?error",
                                            feedback.get("compile_errors", ""), re.M)}
    bad_names = {(c["suite"], c["name"]) for c in feedback.get("failed_tests", [])}
    out: list[str] = []
    i = 0
    removed = 0
    while i < len(lines):
        m = re.match(r"TEST\((\w+),\s*(\w+)\)", lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j] != "}":
            j += 1
        block_numbers = set(range(i + 1, j + 2))
        if (m.group(1), m.group(2)) in bad_names or block_numbers & bad_lines:
            removed += 1
            if out and out[-1].startswith("// Target:"):
                out.pop()
        else:
            out.extend(lines[i: j + 1])
        i = j + 1
    if "TEST(" not in "\n".join(out):
        out += ["TEST(Demo, NothingLeftToTest) {", "  SUCCEED();", "}", ""]
    return "\n".join(out)


class DemoProvider(AIProvider):
    id = "demo"
    label = "Offline demo (no AI)"
    description = ("Built-in rule-based generator for trying the tool without an API key. "
                   "Writes simple smoke tests, not real assertions.")
    allow_custom_model = False

    def list_models(self) -> list[ModelInfo]:
        return [ModelInfo("smoke-tests", "Smoke test generator")]

    def generate(self, request: GenerationRequest) -> str:
        ctx = request.context
        code = _repair(ctx) if ctx.get("task") == "repair" and ctx.get("previous_code") else _generate(ctx)
        return "```cpp\n" + code + "\n```"
