"""Concrete next-step hints by exit code — no 'see docs' only."""

from __future__ import annotations

from typing import Any

import chronoforge.exit_codes as XC


def next_steps(exit_code: int, *, context: dict[str, Any] | None = None) -> list[str]:
    ctx = context or {}
    code = int(exit_code)
    out = ctx.get("out") or ctx.get("path") or "runs/demo"
    case_id = ctx.get("case_id")
    table: dict[int, list[str]] = {
        XC.NO_COUNTEREXAMPLE: [
            f"chronoforge run --seed 7 --buggy --out {out}",
            "chronoforge shrink --seed 7 --by send --verify",
            "chronoforge honesty --json  # ready=false is normal",
        ],
        XC.GENERIC_FAIL: [
            "chronoforge doctor --seed 42",
            "chronoforge lint examples/inbox_agent.py",
        ],
        XC.COUNTEREXAMPLE: [
            f"chronoforge repro {out} --emit-env",
            "chronoforge case pin <case_id> --expect fail  # after run registered case",
            "Edit agent → chronoforge_repro (MCP) on same out",
        ],
        XC.VACUOUS: [
            "chronoforge run --seed 42 --out runs/vac — check invariant antecedent",
            "Drop --strict or change seed if vacuity is expected",
        ],
        XC.ENVELOPE_VIOLATION: [
            "Set PYTHONHASHSEED=0",
            "chronoforge doctor --determinism",
        ],
        XC.REPLAY_DRIFT: [
            f"chronoforge repro {out} --emit-env --repeat 2",
            "Compare fingerprint / chronoforge_version; re-bundle after intentional change",
        ],
        XC.BUDGET_EXHAUSTED: [
            "chronoforge explore --budget-steps 5000 --seed-start 0",
            "Narrow seed space or raise budget — exit 42 ≠ PASS",
        ],
        XC.USAGE_CONFIG: [
            "Pass path= or --case-id; hybrid needs --egress-allow + --egress-cassette",
        ],
        XC.BUNDLE_TAMPERED: [
            f"chronoforge verify-bundle {out}",
            "Rebuild bundle after code change; do not hand-edit bundle.json",
        ],
        XC.SHRINK_NOT_REPRODUCIBLE: [
            "chronoforge shrink --seed 7 --by send --verify  # re-check",
            "chronoforge doctor --seed 7 --buggy",
        ],
        XC.BUNDLE_SCHEMA_UNSUPPORTED: [
            "Upgrade chronoforge or rebuild bundle with current schema_version",
        ],
        XC.CASSETTE_INVALID: [
            "chronoforge cassette-validate PATH --strict-schema",
        ],
        XC.SCHEMA_MISMATCH: [
            "chronoforge cassette-validate PATH --strict-schema",
            "Regenerate cassette under current schema_version",
        ],
        XC.PIN_VIOLATION: [
            "chronoforge case check --format json",
            "Re-pin after intentional behavior change: chronoforge case pin ID --expect …",
        ],
        XC.PLAN_ONLY: [
            "Remove --plan and run for real, or act on plan.seeds / plan.budget",
        ],
        XC.HISTORY_ANOMALY: [
            "chronoforge history-check PATH --format json",
            "Inspect anomalies[] / vacuous — not a linearizability certificate",
        ],
        XC.FORK_INVALID: [
            "chronoforge fork RUN --at N --choose V  # N within 0..len(choices)",
            "Ensure choices.json exists in the run dir",
        ],
    }
    steps = list(table.get(code, ["chronoforge honesty --json", "docs/TROUBLESHOOTING.md"]))
    if case_id:
        steps = [s.replace("<case_id>", str(case_id)) for s in steps]
        if code == XC.COUNTEREXAMPLE:
            steps[1] = f"chronoforge case pin {case_id} --expect fail"
    if code == 60 and ctx.get("code") == "blackbox_ref_unresolved":
        steps = [
            "Resolve blackbox_ref to a ChronoForge bundle path",
            "chronoforge import-blackbox --artifact PATH  # dry-run",
            "docs/BLACKBOX_BRIDGE.md — two MCPs, no merge",
        ]
    return steps[:3]
