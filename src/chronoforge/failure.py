"""Stable failure fingerprints — triage / dedup (not PASS)."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def _canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def make_failure_id(
    *,
    invariant: str | None,
    witness: Any = None,
    vacuity: Any = None,
    buggy: bool | None = None,
) -> str:
    blob = _canon(
        {
            "invariant": invariant or "",
            "witness": witness,
            "vacuity": vacuity,
            "buggy": buggy,
        }
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def make_shrink_hash(payload: dict[str, Any]) -> str:
    """Hash of shrink result shape (size fields + witness) — idempotency observation."""
    interesting = {
        "shrunk": payload.get("shrunk"),
        "verified": payload.get("verified"),
        "vacuous": payload.get("vacuous"),
        "diff": payload.get("diff"),
        "by": payload.get("by"),
        "seed": payload.get("seed"),
        "minimal_sends": payload.get("minimal_sends") or payload.get("size"),
    }
    return hashlib.sha256(_canon(interesting).encode("utf-8")).hexdigest()[:16]
