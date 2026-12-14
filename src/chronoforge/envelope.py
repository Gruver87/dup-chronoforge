"""Determinism env envelope v1 lite — hash of observed host knobs.

Matching hash means these env bytes matched under envelope_v1 — not PASS,
not cross-host absolute determinism, not hypervisor fidelity.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

ENVELOPE_SCHEMA = "dup.chronoforge.envelope/1"
ENVELOPE_VERSION = 1

# Soft fields may differ without failing hard compare (still reported).
_SOFT_KEYS = frozenset({"cwd", "hostname", "python_patch", "processor"})


def capture_envelope(*, cwd: str | None = None) -> dict[str, Any]:
    """Capture a canonical env snapshot for stamping into bundles/doctor."""
    py = sys.version_info
    body = {
        "schema": ENVELOPE_SCHEMA,
        "envelope_version": ENVELOPE_VERSION,
        "python": {
            "major": py.major,
            "minor": py.minor,
            "micro": py.micro,
            "implementation": platform.python_implementation(),
        },
        "platform": {
            "system": platform.system(),
            "machine": platform.machine(),
            "release": platform.release(),
        },
        "env": {
            "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED"),
            "TZ": os.environ.get("TZ"),
            "LANG": os.environ.get("LANG"),
            "LC_ALL": os.environ.get("LC_ALL"),
            "SOURCE_DATE_EPOCH": os.environ.get("SOURCE_DATE_EPOCH"),
        },
        "process": {
            "cwd": str(Path(cwd or Path.cwd()).resolve()),
            "executable": str(Path(sys.executable).resolve()),
            "hostname": platform.node(),
            "recursionlimit": sys.getrecursionlimit(),
        },
        "ready": False,
        "honesty": (
            "Envelope bounds claimed determinism — not PASS / not soak / "
            "not fidelity outside these knobs."
        ),
    }
    body["envelope_hash"] = envelope_hash(body)
    return body


def _canonical_for_hash(env: dict[str, Any]) -> dict[str, Any]:
    """Drop soft / derived fields before hashing hard identity."""
    out = {
        "envelope_version": env.get("envelope_version", ENVELOPE_VERSION),
        "python": {
            "major": (env.get("python") or {}).get("major"),
            "minor": (env.get("python") or {}).get("minor"),
            "implementation": (env.get("python") or {}).get("implementation"),
        },
        "platform": {
            "system": (env.get("platform") or {}).get("system"),
            "machine": (env.get("platform") or {}).get("machine"),
        },
        "env": dict(env.get("env") or {}),
        "process": {
            "recursionlimit": (env.get("process") or {}).get("recursionlimit"),
        },
    }
    return out


def envelope_hash(env: dict[str, Any]) -> str:
    blob = json.dumps(
        _canonical_for_hash(env),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def compare_envelopes(
    expected: dict[str, Any],
    actual: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare stamped envelope to current (or provided) capture."""
    act = actual or capture_envelope()
    exp_hash = expected.get("envelope_hash") or envelope_hash(expected)
    act_hash = act.get("envelope_hash") or envelope_hash(act)
    hard_same = exp_hash == act_hash
    soft_diffs: list[dict[str, Any]] = []
    for key in ("cwd", "hostname", "executable"):
        ev = (expected.get("process") or {}).get(key)
        av = (act.get("process") or {}).get(key)
        if ev != av:
            soft_diffs.append({"field": f"process.{key}", "expected": ev, "actual": av})
    py_e = expected.get("python") or {}
    py_a = act.get("python") or {}
    if py_e.get("micro") != py_a.get("micro"):
        soft_diffs.append(
            {
                "field": "python.micro",
                "expected": py_e.get("micro"),
                "actual": py_a.get("micro"),
            }
        )
    return {
        "schema": "dup.chronoforge.envelope_compare/1",
        "ok": hard_same,
        "hard_match": hard_same,
        "expected_hash": exp_hash,
        "actual_hash": act_hash,
        "soft_diffs": soft_diffs,
        "soft_drift": bool(soft_diffs),
        "ready": False,
        "honesty": (
            "hard_match=false → ENVELOPE_VIOLATION class drift. "
            "soft_drift alone is observation — not PASS."
        ),
    }
