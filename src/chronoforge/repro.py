"""One-command replay from a bundle — shared by CLI and MCP."""

from __future__ import annotations

import hashlib
import os
import platform
from pathlib import Path
from typing import Any

from chronoforge import __version__
from chronoforge.bundle import read_bundle
from chronoforge.cassette import Cassette
from chronoforge.exit_codes import COUNTEREXAMPLE, NO_COUNTEREXAMPLE, REPLAY_DRIFT
from chronoforge.harness import check_run, run_inbox_agent


_SECRET_NAME_MARKERS = (
    "KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "PASSWD",
    "CREDENTIAL",
    "AUTHORIZATION",
)


def emit_env_snapshot() -> dict[str, Any]:
    core = Path(__file__).resolve().parent
    core_hash = hashlib.sha256(
        "".join(sorted(p.name for p in core.glob("*.py"))).encode("utf-8")
    ).hexdigest()[:16]
    redacted = sorted(
        name
        for name in os.environ
        if any(m in name.upper() for m in _SECRET_NAME_MARKERS)
    )
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "system": platform.system(),
        "package_version": __version__,
        "core_modules_hash": core_hash,
        "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED"),
        "redacted": redacted,
        "redacted_note": "names only — values never emitted",
    }


def emit_repro_script(path: Path | str, *, expected_exit: int | None = None) -> str:
    """One-line copy-paste repro for issues (paths as posix). Not PASS."""
    p = Path(path).resolve()
    target = p if p.name == "bundle.json" or p.suffix == ".json" else p
    exp = "" if expected_exit is None else f"  # expect exit {expected_exit}"
    return f'PYTHONHASHSEED=0 chronoforge repro "{target.as_posix()}" --emit-env{exp}'


def repro_bundle(
    path: Path | str,
    *,
    invariant_id: str = "no_double_send",
    emit_env: bool = False,
    dry_run: bool = False,
    repeat: int = 1,
    emit_script: bool = False,
) -> tuple[dict[str, Any], int]:
    """Replay bundle seed/chaos/buggy; return (payload, exit_code). ready=false."""
    bundle = read_bundle(path)
    seed = bundle.get("seed", 42)
    buggy = bool(bundle.get("buggy_double_send"))
    chaos = dict(bundle.get("chaos") or {})
    expected = bundle.get("trace_hash")
    rcv = bundle.get("replay_contract_version")
    agent_hint = (
        "Cursor fix-loop: (1) chronoforge_run buggy → (2) edit code → "
        "(3) chronoforge_repro on the same out/bundle → read same_trace_hash/check. "
        "same_trace_hash=true after a 'fix' usually means the bug is still there. "
        "Sibling MCP dup-blackbox may record the session — never merge tool lists."
    )
    if dry_run:
        payload = {
            "schema_version": "cf-repro/1",
            "dry_run": True,
            "path": str(path),
            "seed": seed,
            "buggy_double_send": buggy,
            "expected": expected,
            "same_trace_hash": None,
            "replay_contract_version": rcv if rcv is not None else 1,
            "ready": False,
            "honesty": "dry_run plan only — not executed, not PASS.",
            "agent_hint": agent_hint,
        }
        if emit_env:
            payload["env"] = emit_env_snapshot()
        if emit_script:
            payload["script"] = emit_repro_script(path)
        return payload, NO_COUNTEREXAMPLE

    reps = max(1, min(int(repeat), 5))
    hashes: list[str] = []
    last_check: dict[str, Any] = {}
    for _ in range(reps):
        result = run_inbox_agent(
            seed=seed,
            cassette=Cassette(mode="record"),
            chaos=chaos,
            buggy_double_send=buggy,
        )
        last_check = check_run(result, invariant_id)
        hashes.append(str(result.get("trace_hash")))
    got = hashes[-1]
    same = all(h == expected for h in hashes)
    stable = len(set(hashes)) == 1
    code = REPLAY_DRIFT if not same else (NO_COUNTEREXAMPLE if last_check.get("ok") else COUNTEREXAMPLE)
    payload = {
        "schema_version": "cf-repro/1",
        "dry_run": False,
        "same_trace_hash": same,
        "stable": stable,
        "repeats": reps,
        "hashes": hashes,
        "expected": expected,
        "got": got,
        "seed": seed,
        "buggy_double_send": buggy,
        "check": last_check,
        "path": str(path),
        "replay_contract_version": rcv if rcv is not None else 1,
        "diff": None if same else {"expected_trace_hash": expected, "got_trace_hash": got},
        "divergence_point": None
        if same
        else {
            "field": "trace_hash",
            "expected_digest": expected,
            "actual_digest": got,
            "event_kind": "trace",
        },
        "ready": False,
        "honesty": (
            "repro matches bytes under this envelope — not PASS. "
            "After a code fix: same_trace_hash may stay true (bug remains) or flip (behavior changed)."
        ),
        "agent_hint": agent_hint,
    }
    if emit_env:
        payload["env"] = emit_env_snapshot()
    if emit_script:
        payload["script"] = emit_repro_script(path, expected_exit=code)
    if not same:
        return payload, REPLAY_DRIFT
    if last_check.get("ok"):
        return payload, NO_COUNTEREXAMPLE
    return payload, COUNTEREXAMPLE
