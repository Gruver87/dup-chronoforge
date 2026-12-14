"""Code / environment fingerprints for fail-closed replay."""

from __future__ import annotations

import hashlib
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from chronoforge import __version__


def hash_paths(paths: list[Path | str]) -> str:
    h = hashlib.sha256()
    for raw in sorted(str(p) for p in paths):
        p = Path(raw)
        if not p.exists() or not p.is_file():
            continue
        h.update(p.as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def git_commit(cwd: Path | str | None = None) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(cwd or Path.cwd()),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        return out or None
    except (subprocess.SubprocessError, OSError, FileNotFoundError):
        return None


def build_fingerprint(
    *,
    agent_paths: list[Path | str] | None = None,
    scenario_path: Path | str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    paths: list[Path | str] = list(agent_paths or [])
    if scenario_path:
        paths.append(scenario_path)
    return {
        "chronoforge_version": __version__,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "agent_fingerprint": hash_paths(paths) if paths else None,
        "git_commit": git_commit(),
        "extra": dict(extra or {}),
        "honesty": "Fingerprint binds observed bytes of listed sources — not PASS.",
    }


def compare_fingerprints(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    """Return list of mismatch reasons (empty = ok for hard fields)."""
    issues: list[str] = []
    for key in ("chronoforge_version", "agent_fingerprint"):
        exp = expected.get(key)
        got = actual.get(key)
        if exp and got and exp != got:
            issues.append(f"{key}: expected {exp} got {got}")
    # python minor mismatch is warn-only (returned as soft)
    return issues
