"""Canonical event trace + stable hash."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class TraceLog:
    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []

    def emit(self, kind: str, **fields: Any) -> dict[str, Any]:
        ev = {"i": len(self._events), "kind": kind, **fields}
        self._events.append(ev)
        return ev

    @property
    def events(self) -> list[dict[str, Any]]:
        return list(self._events)

    def canonical_bytes(self) -> bytes:
        return json.dumps(self._events, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )

    def trace_hash(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()

    def save(self, path: Path | str) -> Path:
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema": "dup.chronoforge.trace/1",
            "trace_hash": self.trace_hash(),
            "events": self._events,
            "honesty": "trace_hash is bytes of this journal — not PASS.",
        }
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return dest

    @classmethod
    def load(cls, path: Path | str) -> "TraceLog":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        tr = cls()
        tr._events = list(data.get("events") or [])
        return tr

    def diff(self, other: "TraceLog") -> list[dict[str, Any]]:
        diffs: list[dict[str, Any]] = []
        n = max(len(self._events), len(other._events))
        for i in range(n):
            a = self._events[i] if i < len(self._events) else None
            b = other._events[i] if i < len(other._events) else None
            if a != b:
                diffs.append({"i": i, "left": a, "right": b})
        return diffs
