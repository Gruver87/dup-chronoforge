"""Seed-space exploration — find first failing seed (until-fail)."""

from __future__ import annotations

from typing import Any, Callable

from chronoforge.harness import check_run, run_inbox_agent
from chronoforge.sched import SeedTree


def explore_seeds(
    *,
    base_seed: int | str = 1,
    count: int = 50,
    budget_steps: int | None = None,
    until_fail: bool = True,
    chaos: dict[str, float] | None = None,
    buggy_double_send: bool = False,
    invariant_id: str = "no_double_send",
    runner: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Derive seeds from ``base_seed`` within a step budget and run until fail or exhausted."""
    steps = int(budget_steps if budget_steps is not None else count)
    if steps < 1:
        raise ValueError("budget_steps/count must be >= 1")
    tree = SeedTree(base_seed)
    tried: list[dict[str, Any]] = []
    failing: dict[str, Any] | None = None

    for i in range(steps):
        seed = tree.derive("explore", i)
        if runner is None:
            result = run_inbox_agent(
                seed=seed,
                chaos=chaos,
                buggy_double_send=buggy_double_send,
            )
        else:
            result = runner(seed=seed)
        check = check_run(result, invariant_id)
        row = {
            "i": i,
            "seed": seed,
            "trace_hash": result.get("trace_hash"),
            "ok": check.get("ok"),
            "detail": check.get("detail"),
        }
        tried.append(row)
        if not check.get("ok"):
            failing = {
                "seed": seed,
                "check": check,
                "trace_hash": result.get("trace_hash"),
                "result": {k: v for k, v in result.items() if k != "events"},
                "events": result.get("events"),
            }
            if until_fail:
                break

    found = failing is not None
    exhausted = (not found) and len(tried) >= steps
    status = "violated" if found else ("incomplete" if exhausted else "ok")
    return {
        "base_seed": base_seed,
        "budget_steps": steps,
        "tried": len(tried),
        "trials": tried,
        "failing": failing,
        "found_failure": found,
        "budget_exhausted": exhausted,
        "status": status,
        "event": (
            {"event": "budget_exhausted", "steps": len(tried), "budget": steps}
            if exhausted
            else None
        ),
        "ready": False,
        "honesty": "Exploration lists observed failures — not coverage / not PASS.",
    }


def minimal_failing_seed(
    seeds: list[int],
    *,
    chaos: dict[str, float] | None = None,
    buggy_double_send: bool = True,
    invariant_id: str = "no_double_send",
) -> dict[str, Any]:
    """Return first failing seed in list order (simple minimizer over explore results)."""
    for seed in seeds:
        result = run_inbox_agent(
            seed=seed,
            chaos=chaos,
            buggy_double_send=buggy_double_send,
        )
        check = check_run(result, invariant_id)
        if not check.get("ok"):
            return {"seed": seed, "check": check, "trace_hash": result.get("trace_hash"), "ready": False}
    return {"seed": None, "check": None, "found": False, "ready": False}
