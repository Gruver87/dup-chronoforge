"""Regression pins — Hypothesis-style expect fail|pass for case_id."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from chronoforge.cases import default_registry_root, load_case
from chronoforge.harness import check_run, run_inbox_agent

PIN_SCHEMA = "dup.chronoforge.pin/1"
Expect = Literal["fail", "pass"]


def pin_path(case_id: str, *, registry: Path | str | None = None) -> Path:
    root = Path(registry) if registry else default_registry_root()
    return root / f"{case_id}.pin.json"


def pin_case(
    case_id: str,
    *,
    expect: Expect,
    registry: Path | str | None = None,
) -> dict[str, Any]:
    case = load_case(case_id, registry=registry)
    if expect not in ("fail", "pass"):
        raise ValueError("expect must be fail|pass")
    record = {
        "schema": PIN_SCHEMA,
        "schema_version": 1,
        "case_id": case_id,
        "expect": expect,
        "out": case.get("out"),
        "seed": case.get("seed"),
        "buggy_double_send": case.get("buggy_double_send"),
        "trace_hash": case.get("trace_hash"),
        "pinned_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ready": False,
        "honesty": "Pin is an anti-regression expect — not PASS.",
    }
    path = pin_path(case_id, registry=registry)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return record


def list_pins(*, registry: Path | str | None = None) -> list[Path]:
    root = Path(registry) if registry else default_registry_root()
    if not root.is_dir():
        return []
    return sorted(root.glob("*.pin.json"))


def check_pin(pin: dict[str, Any]) -> dict[str, Any]:
    """Re-run inbox agent for pin seed/buggy; compare expect vs check.ok."""
    seed = pin.get("seed", 42)
    buggy = bool(pin.get("buggy_double_send"))
    expect = pin.get("expect")
    result = run_inbox_agent(seed=seed, buggy_double_send=buggy)
    check = check_run(result)
    ok = bool(check.get("ok"))
    # expect pass → check.ok True; expect fail → check.ok False
    matched = (expect == "pass" and ok) or (expect == "fail" and not ok)
    return {
        "case_id": pin.get("case_id"),
        "expect": expect,
        "check_ok": ok,
        "matched": matched,
        "trace_hash": result.get("trace_hash"),
        "expected_trace_hash": pin.get("trace_hash"),
        "same_trace_hash": (
            pin.get("trace_hash") is None or result.get("trace_hash") == pin.get("trace_hash")
        ),
        "ready": False,
    }


def check_all_pins(*, registry: Path | str | None = None) -> dict[str, Any]:
    results = []
    for path in list_pins(registry=registry):
        pin = json.loads(path.read_text(encoding="utf-8"))
        if pin.get("schema") != PIN_SCHEMA:
            results.append(
                {
                    "case_id": pin.get("case_id"),
                    "matched": False,
                    "error": f"unsupported pin schema: {pin.get('schema')}",
                    "ready": False,
                }
            )
            continue
        results.append(check_pin(pin))
    violated = [r for r in results if not r.get("matched")]
    return {
        "schema": "dup.chronoforge.pin_check/1",
        "count": len(results),
        "violations": len(violated),
        "results": results,
        "ok": len(violated) == 0,
        "ready": False,
        "honesty": "Pin check is anti-regression observation — not PASS.",
    }
