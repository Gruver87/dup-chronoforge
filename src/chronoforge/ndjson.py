"""NDJSON helpers — schema chronoforge.v1."""

from __future__ import annotations

import json
from typing import Any


SCHEMA = "chronoforge.v1"


def event(kind: str, **fields: Any) -> dict[str, Any]:
    return {"schema": SCHEMA, "kind": kind, "ready": False, **fields}


def dumps_lines(events: list[dict[str, Any]]) -> str:
    return "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in events)


def print_ndjson(payload: dict[str, Any]) -> None:
    print(json.dumps(event("report", **payload), ensure_ascii=False, sort_keys=True))
