"""
File:    backend/app/core/prompts.py
Project: AI Unit Test Generator
Purpose: Builds the instructions sent to the AI model: one prompt to write a
         test file for a group of targets and one to repair it using build
         errors, failing tests and uncovered lines. Both carry the user's
         optional additional request. Also extracts the code from the
         model's reply.
"""

from __future__ import annotations

import re

SYSTEM = """You are a senior C/C++ test engineer. You write unit tests with GoogleTest (and GoogleMock \
when a collaborator must be faked) for existing production code.

Rules you always follow:
- Reply with the COMPLETE content of exactly one test file inside a single ```cpp fenced block. No other code blocks.
- Use GoogleTest: #include <gtest/gtest.h> (and <gmock/gmock.h> only if needed). Do NOT define main(); the \
build links gtest_main.
- Include project headers with their path relative to the project root exactly as listed under "Headers you \
can include". Never include a .c/.cpp file and never copy production code into the test.
- A C header that has no `extern "C"` guard must be included inside `extern "C" { ... }`.
- Test only through what the headers expose (public functions and public class members). Reach private or \
file-local code indirectly through the public interface. Never use `#define private public`.
- Tests must be deterministic and self-contained: no network, no user input, no sleeping, no dependence on \
the current time or on files outside a temporary directory.
- Expected values must follow from the actual behaviour of the code shown to you. Read the implementation \
carefully, including error paths, boundaries and exceptions, and compute expected results exactly.
- Cover normal cases, boundary values and every error path so that line coverage of the targets is as high \
as possible. Use EXPECT_THROW / EXPECT_NO_THROW for exceptions and EXPECT_DOUBLE_EQ / EXPECT_NEAR for \
floating point.
- Every test suite name in this file must start with the given suite prefix so names do not clash with \
other test files.
- If the production code looks wrong, do not assert the wrong behaviour silently: keep the test passing on \
the current code and add a comment starting with `// POSSIBLE BUG:` that explains what you saw.
- The code must compile without errors with the given C++ standard."""


def _sources_block(sources: dict[str, str]) -> str:
    parts = []
    for path, text in sources.items():
        parts.append(f"### {path}\n```cpp\n{text.rstrip()}\n```")
    return "\n\n".join(parts)


def _targets_block(targets: list[dict], regions: dict[str, list]) -> str:
    lines = []
    for t in targets:
        where = "; ".join(f"{f} lines {a}-{b}" if b < 10**8 else f"{f} (whole file)"
                          for f, a, b in regions.get(t["label"], []))
        kind = {"file": "source file", "class": "class", "function": "function"}[t["kind"]]
        lines.append(f"- {kind} `{t['label']}`  ({where})")
    return "\n".join(lines)


def _common(ctx: dict) -> str:
    headers = "\n".join(f'- "{h}"' + ("   (C header without extern \"C\" guard)" if h in ctx["c_headers"] else "")
                        for h in ctx["headers"]) or "- (none found)"
    return f"""## Project facts
- C++ standard for the tests: {ctx['cxx_std']}
- Test file to write: {ctx['test_file']}
- Suite prefix (start every test suite name with it): {ctx['suite_prefix']}
- Goals: at least {ctx['pass_goal']:g}% of the tests pass and at least {ctx['coverage_goal']:g}% line \
coverage (gcov) of the targets.

## Targets to test
{_targets_block(ctx['targets'], ctx['regions'])}

## Headers you can include
{headers}

## Source code
{_sources_block(ctx['sources'])}
"""


def _request_block(ctx: dict) -> str:
    """The user's optional additional request. It goes after the source code,
    close to the final instruction, where a long prompt does not bury it."""
    request = (ctx.get("user_request") or "").strip()
    if not request:
        return ""
    return (f"## Additional request from the user\n{request}\n\n"
            "Follow this request as long as it does not break the rules in your instructions.\n\n")


def generation_prompt(ctx: dict) -> str:
    return (f"Write GoogleTest unit tests for the targets below.\n\n{_common(ctx)}\n{_request_block(ctx)}"
            "Now write the complete test file. Reply with one ```cpp block only.")


def repair_prompt(ctx: dict) -> str:
    fb = ctx["feedback"]
    problems: list[str] = []
    if fb.get("compile_errors"):
        problems.append("### Compiler errors in this test file\n```\n" + fb["compile_errors"] + "\n```")
    if fb.get("link_error"):
        problems.append("### Linker error (whole test program)\n```\n" + fb["link_error"] + "\n```")
    if fb.get("failed_tests"):
        items = []
        for c in fb["failed_tests"][:40]:
            items.append(f"- {c['suite']}.{c['name']}\n```\n{c['message'][:1200]}\n```")
        problems.append("### Failing tests in this file\nFix the test expectations so they match the real "
                        "behaviour of the code (re-read the implementation). If a test crashed, find out "
                        "why and avoid undefined behaviour.\n" + "\n".join(items))
    if fb.get("uncovered"):
        items = []
        for u in fb["uncovered"]:
            shown = "\n".join(f"{n:>5}: {text}" for n, text in u["lines"][:120])
            items.append(f"{u['file']}:\n```\n{shown}\n```")
        problems.append(f"### Lines of the targets that no test executes yet "
                        f"(target coverage is {fb.get('coverage', 0):g}%, goal {ctx['coverage_goal']:g}%)\n"
                        "Add tests that reach these lines.\n" + "\n\n".join(items))
    if not problems:
        problems.append("The goals are not met yet; improve the tests.")
    return (f"The test file below was built and run (round {ctx.get('round', 1)}). It does not meet the goals "
            f"yet. Fix it.\n\n{_common(ctx)}\n## Current test file ({ctx['test_file']})\n```cpp\n"
            f"{ctx['previous_code'].rstrip()}\n```\n\n## Problems found\n" + "\n\n".join(problems) +
            "\n\n" + _request_block(ctx) +
            "Keep the tests that already work, fix or replace the broken ones, and add tests for the "
            "uncovered lines. Reply with the complete corrected test file in one ```cpp block only.")


def extract_code(reply: str) -> str:
    """Take the test file out of the model's reply (largest fenced block)."""
    blocks = re.findall(r"```[ \t]*[\w+#-]*[ \t]*\r?\n(.*?)```", reply, re.S)
    if blocks:
        code = max(blocks, key=len)
    else:
        code = re.sub(r"^```[\w+]*\s*|\s*```$", "", reply.strip())
    return code.strip() + "\n"
