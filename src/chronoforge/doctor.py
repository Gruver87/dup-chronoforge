"""Doctor — dual-run determinism check + first divergence."""

from __future__ import annotations

from typing import Any, Callable

from chronoforge.trace import TraceLog


def first_divergence(
    left: list[dict[str, Any]], right: list[dict[str, Any]]
) -> dict[str, Any] | None:
    n = max(len(left), len(right))
    for i in range(n):
        a = left[i] if i < len(left) else None
        b = right[i] if i < len(right) else None
        if a == b:
            continue
        if a is None or b is None:
            return {
                "index": i,
                "field": "event",
                "expected": a,
                "actual": b,
                "reason": "length or missing event",
            }
        for key in sorted(set(a) | set(b)):
            if a.get(key) != b.get(key):
                return {
                    "index": i,
                    "field": key,
                    "expected": a.get(key),
                    "actual": b.get(key),
                    "reason": "field mismatch",
                    "left_kind": a.get("kind"),
                    "right_kind": b.get("kind"),
                }
        return {
            "index": i,
            "field": "*",
            "expected": a,
            "actual": b,
            "reason": "event mismatch",
        }
    return None


def run_twice(
    runner: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    """Execute ``runner`` twice; compare trace_hash and events."""
    a = runner()
    b = runner()
    ha = a.get("trace_hash")
    hb = b.get("trace_hash")
    div = first_divergence(list(a.get("events") or []), list(b.get("events") or []))
    same = ha == hb and div is None
    return {
        "ok": same,
        "same_trace_hash": ha == hb,
        "trace_hash_a": ha,
        "trace_hash_b": hb,
        "first_divergence": div,
        "ready": False,
        "ready_reason": "Doctor observes dual-run equality — never PASS / soak.",
        "honesty": "ok=true means two runs matched; not production readiness.",
    }


def doctor_inbox(
    *,
    seed: int | str = 42,
    chaos: dict[str, float] | None = None,
    buggy_double_send: bool = False,
) -> dict[str, Any]:
    from chronoforge.harness import run_inbox_agent

    def _once() -> dict[str, Any]:
        return run_inbox_agent(
            seed=seed,
            chaos=chaos,
            buggy_double_send=buggy_double_send,
        )

    report = run_twice(_once)
    report["seed"] = seed
    report["chaos"] = chaos or {}
    report["buggy_double_send"] = buggy_double_send
    return report


def compare_trace_files(path_a: str, path_b: str) -> dict[str, Any]:
    a = TraceLog.load(path_a)
    b = TraceLog.load(path_b)
    div = first_divergence(a.events, b.events)
    return {
        "ok": a.trace_hash() == b.trace_hash() and div is None,
        "trace_hash_a": a.trace_hash(),
        "trace_hash_b": b.trace_hash(),
        "first_divergence": div,
        "ready": False,
    }
