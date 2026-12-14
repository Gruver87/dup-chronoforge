"""LLM / tool boundary cassettes — record / replay / strict."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

Mode = Literal["record", "replay", "strict"]


def canonical_key(payload: dict[str, Any]) -> str:
    """Stable hash key for a boundary request."""
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class CassetteMiss(RuntimeError):
    """Raised in replay/strict when no recorded response exists."""


class Cassette:
    def __init__(self, path: Path | str | None = None, mode: Mode = "record") -> None:
        self.path = Path(path) if path else None
        self.mode: Mode = mode
        self._entries: dict[str, Any] = {}
        self._hits = 0
        self._misses = 0
        self._writes = 0
        if self.path and self.path.exists() and mode in ("replay", "strict"):
            self.load(self.path)

    def load(self, path: Path | str) -> None:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "entries" not in data:
            raise ValueError("invalid cassette format")
        self._entries = dict(data["entries"])
        self.path = Path(path)

    def save(self, path: Path | str | None = None) -> Path:
        dest = Path(path or self.path or "cassette.json")
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema": "dup.chronoforge.cassette/1",
            "entries": self._entries,
            "stats": self.stats(),
            "honesty": "Cassette is recorded bytes — not PASS / not soak.",
        }
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.path = dest
        return dest

    def call(self, kind: str, request: dict[str, Any], producer: Any = None) -> Any:
        """Fetch or record a boundary response.

        ``producer`` is a zero-arg callable used only in ``record`` mode.
        """
        key = canonical_key({"kind": kind, "request": request})
        if self.mode in ("replay", "strict"):
            if key not in self._entries:
                self._misses += 1
                raise CassetteMiss(f"cassette miss kind={kind} key={key[:12]}")
            self._hits += 1
            return self._entries[key]["response"]
        # record
        if producer is None:
            raise ValueError("producer required in record mode")
        response = producer() if callable(producer) else producer
        self._entries[key] = {"kind": kind, "request": request, "response": response}
        self._writes += 1
        return response

    def stats(self) -> dict[str, int]:
        return {
            "entries": len(self._entries),
            "hits": self._hits,
            "misses": self._misses,
            "writes": self._writes,
        }

    def slice_keys(self, keys: list[str]) -> "Cassette":
        out = Cassette(mode="replay")
        for k in keys:
            if k in self._entries:
                out._entries[k] = self._entries[k]
        return out
