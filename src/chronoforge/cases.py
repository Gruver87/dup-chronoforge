"""Deterministic case_id registry (file-backed, fail-closed)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "dup.chronoforge.case/1"


def default_registry_root() -> Path:
    return Path(".chronoforge") / "cases"


def make_case_id(*, seed: Any, buggy: bool, trace_hash: str | None, out: str | None = None) -> str:
    blob = json.dumps(
        {
            "seed": seed,
            "buggy": bool(buggy),
            "trace_hash": trace_hash or "",
            "out": out or "",
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def register_case(
    *,
    seed: Any,
    buggy: bool,
    trace_hash: str | None,
    out: str | None = None,
    blackbox_ref: str | None = None,
    blackbox_status: str = "none",
    corpus_fingerprint: str | None = None,
    registry: Path | str | None = None,
) -> dict[str, Any]:
    root = Path(registry) if registry else default_registry_root()
    root.mkdir(parents=True, exist_ok=True)
    cid = make_case_id(seed=seed, buggy=buggy, trace_hash=trace_hash, out=out)
    record = {
        "schema": SCHEMA,
        "case_id": cid,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": seed,
        "buggy_double_send": bool(buggy),
        "trace_hash": trace_hash,
        "out": out,
        "blackbox_ref": blackbox_ref,
        "blackbox_status": blackbox_status,
        "corpus_fingerprint": corpus_fingerprint,
        "ready": False,
        "honesty": "case_id addresses an observed witness — not PASS.",
    }
    path = root / f"{cid}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return record


def load_case(case_id: str, *, registry: Path | str | None = None) -> dict[str, Any]:
    root = Path(registry) if registry else default_registry_root()
    path = root / f"{case_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"unknown case_id: {case_id}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError(f"unsupported case schema: {data.get('schema')}")
    return data


def corpus_fingerprint(digests: list[str]) -> str:
    parts = sorted(d for d in digests if d)
    blob = "\n".join(parts).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()
