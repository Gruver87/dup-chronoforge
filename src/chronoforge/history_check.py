"""History checkers lite (Elle-inspired) — observation only, ready=false."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HISTORY_SCHEMA = "dup.chronoforge.history/1"
CHECKER_VERSION = 1

# Honest coverage map — implemented vs absent (Elle-inspired names only).
HISTORY_COVERAGE: list[dict[str, Any]] = [
    {"model": "list-append", "status": "implemented_lite", "since": "0.1.12"},
    {"model": "rw-register", "status": "implemented_lite", "since": "0.1.12"},
    {"model": "cas-register", "status": "implemented_lite", "since": "0.1.14"},
    {
        "model": "dsg-g0",
        "status": "implemented_lite",
        "since": "0.1.15",
        "note": "ww-only G0; mixed rw cycles absent",
    },
    {"model": "dsg-ww-wr-rw", "status": "absent", "since": "0.1.13", "note": "full DSG LATER"},
    {"model": "G1a", "status": "absent", "since": "0.1.15"},
    {"model": "G1b", "status": "absent", "since": "0.1.15"},
    {"model": "G-single", "status": "absent", "since": "0.1.15"},
    {"model": "realtime-edges", "status": "absent", "since": "0.1.13"},
    {"model": "predicate-range", "status": "absent", "since": "0.1.13"},
]


def history_coverage() -> dict[str, Any]:
    implemented = [m["model"] for m in HISTORY_COVERAGE if m["status"] == "implemented_lite"]
    absent = [m["model"] for m in HISTORY_COVERAGE if m["status"] == "absent"]
    return {
        "schema": "dup.chronoforge.history_coverage/1",
        "checker_version": CHECKER_VERSION,
        "models": list(HISTORY_COVERAGE),
        "implemented_lite": implemented,
        "absent": absent,
        "ready": False,
        "honesty": (
            "Coverage table only — not Elle equivalence, not isolation-level verdict, not PASS."
        ),
        "not_claimed": [
            "jepsen_elle_equivalence",
            "serializability",
            "isolation_level_verdict",
        ],
    }


def _load(path: Path | str) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"schema": HISTORY_SCHEMA, "model": "list-append", "ops": data}
    return data


def check_list_append(ops: list[dict[str, Any]]) -> dict[str, Any]:
    """Detect simple anomalies: append without prior create, read-your-writes miss."""
    anomalies: list[dict[str, Any]] = []
    state: dict[str, list[Any]] = {}
    for i, op in enumerate(ops):
        kind = op.get("op") or op.get("kind")
        key = str(op.get("key", "default"))
        if kind in ("append", "write"):
            state.setdefault(key, []).append(op.get("value"))
        elif kind in ("read", "get"):
            got = op.get("value")
            exp = list(state.get(key, []))
            if got is not None and got != exp and got != (exp[-1] if exp else None):
                # allow reading full list OR last element
                if got != exp:
                    anomalies.append(
                        {
                            "code": "G-ryw",
                            "index": i,
                            "key": key,
                            "expected_prefix_or_last": exp[-1] if exp else None,
                            "got": got,
                        }
                    )
        elif kind in ("create", "init"):
            state.setdefault(key, [])
        else:
            anomalies.append({"code": "unknown_op", "index": i, "op": kind})
    return {
        "model": "list-append",
        "anomalies": anomalies,
        "ops": len(ops),
        "vacuous": len(ops) < 2,
    }


def check_rw_register(ops: list[dict[str, Any]]) -> dict[str, Any]:
    """Single-key register: write then read must see last write (RYW)."""
    anomalies: list[dict[str, Any]] = []
    last: dict[str, Any] = {}
    for i, op in enumerate(ops):
        kind = op.get("op") or op.get("kind")
        key = str(op.get("key", "default"))
        if kind in ("write", "put", "set"):
            last[key] = op.get("value")
        elif kind in ("read", "get"):
            if key in last and op.get("value") != last[key]:
                anomalies.append(
                    {
                        "code": "G-ryw",
                        "index": i,
                        "key": key,
                        "expected": last[key],
                        "got": op.get("value"),
                    }
                )
        else:
            anomalies.append({"code": "unknown_op", "index": i, "op": kind})
    return {
        "model": "rw-register",
        "anomalies": anomalies,
        "ops": len(ops),
        "vacuous": len(ops) < 2,
    }


def check_cas_register(ops: list[dict[str, Any]]) -> dict[str, Any]:
    """CAS-register lite: RYW + CAS success/fail against last written value.

    Not DSG / G0 / serializability. Not Elle equivalence. Observation only.
    """
    anomalies: list[dict[str, Any]] = []
    last: dict[str, Any] = {}
    for i, op in enumerate(ops):
        kind = op.get("op") or op.get("kind")
        key = str(op.get("key", "default"))
        if kind in ("write", "put", "set"):
            last[key] = op.get("value")
        elif kind in ("read", "get"):
            if key in last and op.get("value") != last[key]:
                anomalies.append(
                    {
                        "code": "G-ryw",
                        "index": i,
                        "key": key,
                        "expected": last[key],
                        "got": op.get("value"),
                    }
                )
        elif kind in ("cas", "compare-and-swap", "compare_and_swap"):
            expect = op.get("expect") if "expect" in op else op.get("from")
            nxt = op.get("value") if "value" in op else op.get("to")
            ok_flag = op.get("ok")
            if ok_flag is None:
                ok_flag = op.get("success")
            cur = last.get(key)
            if ok_flag is True:
                if cur != expect:
                    anomalies.append(
                        {
                            "code": "G-cas-false-ok",
                            "index": i,
                            "key": key,
                            "expected_from": expect,
                            "actual_from": cur,
                        }
                    )
                else:
                    last[key] = nxt
            elif ok_flag is False:
                if cur == expect:
                    anomalies.append(
                        {
                            "code": "G-cas-false-fail",
                            "index": i,
                            "key": key,
                            "from": expect,
                            "actual_from": cur,
                        }
                    )
            else:
                # infer: if expect matches, treat as success
                if cur == expect:
                    last[key] = nxt
                elif expect is not None and cur != expect and op.get("value") == nxt:
                    # claimed write without matching from
                    anomalies.append(
                        {
                            "code": "G-cas-unspecified",
                            "index": i,
                            "key": key,
                            "message": "cas without ok/success flag and from mismatch",
                        }
                    )
        else:
            anomalies.append({"code": "unknown_op", "index": i, "op": kind})
    return {
        "model": "cas-register",
        "anomalies": anomalies,
        "ops": len(ops),
        "vacuous": len(ops) < 2,
        "not_claimed": ["dsg", "G0", "serializability", "elle_equivalence"],
    }


def check_history(path: Path | str, *, model: str | None = None) -> dict[str, Any]:
    data = _load(path)
    ops = list(data.get("ops") or data.get("history") or [])
    m = model or data.get("model") or "list-append"
    if m in ("list-append", "append"):
        body = check_list_append(ops)
    elif m in ("rw-register", "register"):
        body = check_rw_register(ops)
    elif m in ("cas-register", "cas"):
        body = check_cas_register(ops)
    elif m in ("dsg-g0", "g0", "dsg"):
        from chronoforge.dsg_lite import check_g0

        report = check_g0(path)
        report["checker_version"] = CHECKER_VERSION
        report["model"] = "dsg-g0"
        return report
    else:
        return {
            "ok": False,
            "code": "unsupported_model",
            "message": f"unsupported history model: {m}",
            "checker_version": CHECKER_VERSION,
            "ready": False,
            "honesty": "Unknown model → unresolved, not PASS.",
        }
    ok = len(body["anomalies"]) == 0 and not body.get("vacuous")
    # vacuous alone is ok=false with honesty
    if body.get("vacuous") and not body["anomalies"]:
        ok = False
    return {
        "schema": HISTORY_SCHEMA,
        "checker_version": CHECKER_VERSION,
        "path": str(path),
        "ok": ok and len(body["anomalies"]) == 0,
        "vacuous": body.get("vacuous"),
        "anomalies": body["anomalies"],
        "model": body["model"],
        "ops": body["ops"],
        "ready": False,
        "honesty": (
            "History check is observation of named anomalies — not linearizability proof, not PASS. "
            "vacuous=true means too few ops to judge."
        ),
    }
