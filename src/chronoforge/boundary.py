"""Determinism lint — catch wall-clock / RNG / live sockets in agent sources."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

# Patterns that break ChronoForge determinism when used raw in agent code.
_FORBIDDEN_ATTR = {
    ("time", "time"),
    ("time", "sleep"),
    ("time", "monotonic"),
    ("random", "random"),
    ("random", "randint"),
    ("random", "choice"),
    ("uuid", "uuid4"),
    ("uuid", "uuid1"),
}

_FORBIDDEN_CALLS = {
    "time.time",
    "time.sleep",
    "time.monotonic",
    "random.random",
    "random.randint",
    "uuid.uuid4",
    "socket.socket",
    "socket.create_connection",
}

_TEXT_PATTERNS = [
    re.compile(r"\btime\.time\s*\("),
    re.compile(r"\brandom\.random\s*\("),
    re.compile(r"\buuid\.uuid4\s*\("),
    re.compile(r"\bsocket\.socket\s*\("),
]


def lint_source(source: str, *, filename: str = "<agent>") -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        return [{"severity": "error", "msg": f"syntax error: {exc}", "line": exc.lineno}]

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node.func)
            if name in _FORBIDDEN_CALLS:
                findings.append(
                    {
                        "severity": "high",
                        "msg": f"nondeterministic call: {name}",
                        "line": getattr(node, "lineno", None),
                        "rule": "boundary.forbidden_call",
                    }
                )
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            pair = (node.value.id, node.attr)
            if pair in _FORBIDDEN_ATTR:
                findings.append(
                    {
                        "severity": "high",
                        "msg": f"nondeterministic attribute: {pair[0]}.{pair[1]}",
                        "line": getattr(node, "lineno", None),
                        "rule": "boundary.forbidden_attr",
                    }
                )

    # Text fallback for dynamic imports the AST may miss
    for i, line in enumerate(source.splitlines(), 1):
        for pat in _TEXT_PATTERNS:
            if pat.search(line) and not any(f.get("line") == i for f in findings):
                findings.append(
                    {
                        "severity": "medium",
                        "msg": f"text match {pat.pattern}",
                        "line": i,
                        "rule": "boundary.text",
                    }
                )
    return findings


def lint_file(path: Path | str) -> list[dict[str, Any]]:
    p = Path(path)
    return lint_source(p.read_text(encoding="utf-8"), filename=str(p))


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _call_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return ""
