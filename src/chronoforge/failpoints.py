"""Deterministic failpoints (buggify-lite) — no os.urandom / random module."""

from __future__ import annotations

import hashlib
from typing import Any


def failpoint_decision(
    *,
    seed: Any,
    name: str,
    call_index: int,
    p: float = 0.1,
) -> bool:
    """Return whether failpoint fires. Same (seed,name,call_index,p) → same bool."""
    if p <= 0:
        return False
    if p >= 1:
        return True
    blob = f"{seed}|{name}|{call_index}|{p:.6f}".encode("utf-8")
    digest = hashlib.sha256(blob).digest()
    # Map first 8 bytes to [0,1)
    n = int.from_bytes(digest[:8], "big") / float(2**64)
    return n < float(p)


class FailpointRegistry:
    """Named failpoints with call counters; decisions are seed-derived."""

    def __init__(self, seed: Any) -> None:
        self.seed = seed
        self._counts: dict[str, int] = {}
        self.log: list[dict[str, Any]] = []

    def check(self, name: str, *, p: float = 0.1) -> bool:
        idx = self._counts.get(name, 0)
        self._counts[name] = idx + 1
        fired = failpoint_decision(seed=self.seed, name=name, call_index=idx, p=p)
        self.log.append(
            {
                "kind": "failpoint",
                "name": name,
                "call_index": idx,
                "p": float(p),
                "fired": fired,
            }
        )
        return fired
