"""plan_v1 — dry-run JSON before explore/run (specialist UX)."""

from __future__ import annotations

from typing import Any

PLAN_SCHEMA = "dup.chronoforge.plan/1"
REPLAY_CONTRACT_VERSION = 1


def build_explore_plan(
    *,
    seed_start: int = 0,
    budget_steps: int = 1000,
    invariant: str = "no_double_send",
    buggy: bool = True,
) -> dict[str, Any]:
    seeds_preview = list(range(int(seed_start), int(seed_start) + min(8, max(1, budget_steps // 50))))
    return {
        "schema": PLAN_SCHEMA,
        "schema_version": 1,
        "kind": "explore",
        "seed_start": int(seed_start),
        "budget_steps": int(budget_steps),
        "invariant": invariant,
        "buggy_double_send": bool(buggy),
        "seeds_preview": seeds_preview,
        "expected_exit_codes": [0, 10, 42],
        "replay_contract_version": REPLAY_CONTRACT_VERSION,
        "pins_note": "chronoforge case check runs separately — not auto inside explore",
        "ready": False,
        "honesty": "Plan only — not PASS / not executed.",
    }


def build_run_plan(
    *,
    seed: Any = 42,
    out: str = "runs/mcp-demo",
    buggy: bool = False,
    steps: int = 500,
    invariant: str = "no_double_send",
) -> dict[str, Any]:
    return {
        "schema": PLAN_SCHEMA,
        "schema_version": 1,
        "kind": "run",
        "seed": seed,
        "out": out,
        "buggy_double_send": bool(buggy),
        "steps": int(steps),
        "invariant": invariant,
        "expected_exit_codes": [0, 10],
        "replay_contract_version": REPLAY_CONTRACT_VERSION,
        "ready": False,
        "honesty": "Plan only — not PASS / not executed.",
    }
