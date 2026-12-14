"""Fork-lite: branch plan from a choice prefix (not full multiverse explore)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FORK_SCHEMA = "dup.chronoforge.fork_plan/1"
# Multiverse caps lite — plan-time budgets (not full explore scheduler).
DEFAULT_MAX_FORK_DEPTH = 64
DEFAULT_MAX_BRANCHES = 8


def build_fork_plan(
    *,
    choices: list[dict[str, Any]],
    at: int,
    choose: Any,
    parent_out: str | None = None,
    seed: Any = None,
    max_depth: int = DEFAULT_MAX_FORK_DEPTH,
    max_branches: int = DEFAULT_MAX_BRANCHES,
    branch_index: int = 0,
) -> dict[str, Any]:
    if at < 0 or at > len(choices):
        return {
            "ok": False,
            "code": "fork_point_invalid",
            "message": f"fork --at {at} out of range 0..{len(choices)}",
            "ready": False,
        }
    if at > int(max_depth):
        return {
            "ok": False,
            "code": "fork_cap_depth",
            "cap_id": "max_fork_depth",
            "message": f"fork --at {at} exceeds max_depth={max_depth}",
            "max_depth": max_depth,
            "ready": False,
            "honesty": "Cap exceeded — not executed multiverse, not PASS.",
        }
    if branch_index >= int(max_branches):
        return {
            "ok": False,
            "code": "fork_cap_branches",
            "cap_id": "max_branches",
            "message": f"branch_index={branch_index} exceeds max_branches={max_branches}",
            "max_branches": max_branches,
            "ready": False,
            "honesty": "Cap exceeded — not executed multiverse, not PASS.",
        }
    prefix = choices[:at]
    parent_digest = _digest(prefix)
    child_choices = list(prefix) + [{"i": at, "kind": "fork_choose", "value": choose}]
    return {
        "schema": FORK_SCHEMA,
        "ok": True,
        "at": at,
        "choose": choose,
        "seed": seed,
        "parent_out": parent_out,
        "parent_prefix_len": len(prefix),
        "parent_prefix_digest": parent_digest,
        "child_choices_preview": child_choices[-3:],
        "child_choice_count": len(child_choices),
        "caps": {
            "max_depth": max_depth,
            "max_branches": max_branches,
            "branch_index": branch_index,
            "status": "lite",
        },
        "ready": False,
        "honesty": (
            "Fork plan is a branch sketch under caps lite — not executed multiverse, "
            "not PASS. Re-run with pinned choices to explore the branch."
        ),
    }


def fork_from_run(
    run_dir: Path | str,
    *,
    at: int,
    choose: Any,
    max_depth: int = DEFAULT_MAX_FORK_DEPTH,
    max_branches: int = DEFAULT_MAX_BRANCHES,
    branch_index: int = 0,
) -> dict[str, Any]:
    root = Path(run_dir)
    choices_path = root / "choices.json"
    choices: list[dict[str, Any]] = []
    if choices_path.is_file():
        raw = json.loads(choices_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            choices = list(raw)
        elif isinstance(raw, dict):
            choices = list(raw.get("choices") or [])
        else:
            choices = []
    seed = None
    bun = root / "bundle.json"
    if bun.is_file():
        seed = json.loads(bun.read_text(encoding="utf-8")).get("seed")
    plan = build_fork_plan(
        choices=choices,
        at=at,
        choose=choose,
        parent_out=str(root),
        seed=seed,
        max_depth=max_depth,
        max_branches=max_branches,
        branch_index=branch_index,
    )
    if plan.get("ok"):
        out = root / f"fork_at_{at}.json"
        out.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        plan["written"] = str(out)
    return plan


def _digest(choices: list[dict[str, Any]]) -> str:
    import hashlib

    blob = json.dumps(choices, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]
