"""Honesty session ledger — append-only JSONL (observation only)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "dup.chronoforge.session_ledger/1"


def default_sessions_root() -> Path:
    return Path(".chronoforge") / "sessions"


def new_session_id() -> str:
    return uuid.uuid4().hex[:16]


def append_event(
    session_id: str,
    *,
    tool: str,
    claim: str,
    evidence_ref: str | None = None,
    verdict: str = "observed",
    root: Path | str | None = None,
) -> dict[str, Any]:
    base = Path(root) if root else default_sessions_root()
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"{session_id}.jsonl"
    event = {
        "schema": SCHEMA,
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "session_id": session_id,
        "tool": tool,
        "claim": claim,
        "evidence_ref": evidence_ref,
        "verdict": verdict,
        "ready": False,
    }
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    return event


def read_ledger(session_id: str, *, root: Path | str | None = None) -> dict[str, Any]:
    base = Path(root) if root else default_sessions_root()
    path = base / f"{session_id}.jsonl"
    events: list[dict[str, Any]] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return {
        "schema": SCHEMA,
        "session_id": session_id,
        "events": events,
        "count": len(events),
        "ready": False,
        "honesty": "Ledger is an observation journal — not PASS / not audit.",
    }
