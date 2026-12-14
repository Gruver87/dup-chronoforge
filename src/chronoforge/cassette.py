"""LLM / tool boundary cassettes — record / replay / strict."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

Mode = Literal["record", "replay", "strict"]

CASSETTE_SCHEMA = "dup.chronoforge.cassette/1"
CASSETTE_SCHEMA_VERSION = 1
SUPPORTED_CASSETTE_SCHEMA_VERSIONS = frozenset({1})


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
        issues = validate_cassette_data(data)
        if issues:
            raise ValueError("invalid cassette: " + "; ".join(issues))
        self._entries = dict(data["entries"])
        self.path = Path(path)

    def save(self, path: Path | str | None = None) -> Path:
        dest = Path(path or self.path or "cassette.json")
        dest.parent.mkdir(parents=True, exist_ok=True)
        redacted_entries, redacted_keys = redact_cassette_entries(self._entries)
        payload = {
            "schema": CASSETTE_SCHEMA,
            "schema_version": CASSETTE_SCHEMA_VERSION,
            "entries": redacted_entries,
            "stats": self.stats(),
            "redacted_keys": redacted_keys,
            "redaction_version": 1,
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


_SECRET_KEY_MARKERS = (
    "KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "PASSWD",
    "AUTHORIZATION",
    "CREDENTIAL",
    "API_KEY",
)


def _redact_obj(obj: Any, found: list[str]) -> Any:
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            ku = str(k).upper()
            if any(m in ku for m in _SECRET_KEY_MARKERS):
                found.append(str(k))
                out[k] = "<redacted>"
            else:
                out[k] = _redact_obj(v, found)
        return out
    if isinstance(obj, list):
        return [_redact_obj(x, found) for x in obj]
    return obj


def redact_cassette_entries(entries: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Redact secret-like *keys* in request/response before save. Values never logged here."""
    found: list[str] = []
    out = {k: _redact_obj(v, found) for k, v in entries.items()}
    return out, sorted(set(found))


def validate_cassette_data(data: Any, *, strict_schema: bool = False) -> list[str]:
    """Structural validation — fail-closed. Not a coverage claim."""
    issues: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return ["root must be object"]
    schema = data.get("schema")
    if schema is not None and schema != CASSETTE_SCHEMA:
        msg = f"schema mismatch: {schema}"
        if strict_schema:
            issues.append(msg)
        else:
            warnings.append(msg)
    ver = data.get("schema_version", 1)
    try:
        ver_i = int(ver)
    except (TypeError, ValueError):
        ver_i = -1
        issues.append(f"schema_version invalid: {ver}")
    if ver_i not in SUPPORTED_CASSETTE_SCHEMA_VERSIONS:
        msg = f"schema_version unsupported: {ver}"
        if strict_schema:
            issues.append(msg)
        else:
            warnings.append(msg)
    if "entries" not in data:
        return issues + ["missing entries"]
    entries = data["entries"]
    if not isinstance(entries, dict):
        return issues + ["entries must be object"]
    for key, row in entries.items():
        if not isinstance(key, str) or len(key) < 8:
            issues.append(f"bad entry key: {key!r}")
            continue
        if not isinstance(row, dict):
            issues.append(f"entry {key[:12]} not object")
            continue
        if "kind" not in row or "request" not in row or "response" not in row:
            issues.append(f"entry {key[:12]} missing kind/request/response")
        if "request" in row and not isinstance(row["request"], dict):
            issues.append(f"entry {key[:12]} request must be object")
    # stash warnings on function attribute for callers that need them
    validate_cassette_data.last_warnings = warnings  # type: ignore[attr-defined]
    return issues


def validate_cassette_file(path: Path | str, *, strict_schema: bool = False) -> dict[str, Any]:
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    issues = validate_cassette_data(data, strict_schema=strict_schema)
    warnings = list(getattr(validate_cassette_data, "last_warnings", []) or [])
    schema_ok = not any("schema" in i for i in issues)
    return {
        "ok": len(issues) == 0,
        "path": str(p),
        "issues": issues,
        "warnings": warnings,
        "schema_version": data.get("schema_version") if isinstance(data, dict) else None,
        "strict_schema": strict_schema,
        "entries": len(data.get("entries") or {}) if isinstance(data, dict) else 0,
        "ready": False,
        "honesty": "validate ok = structure only — not PASS.",
        "schema_ok": schema_ok,
    }
