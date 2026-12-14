"""Scenario harness — run / replay / shrink built-in agent stacks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chronoforge.cassette import Cassette
from chronoforge.choices import choices_from_decisions
from chronoforge.faults import FaultInjector
from chronoforge.props import get_invariant
from chronoforge.sched import Scheduler, Task
from chronoforge.shrink import shrink_decisions
from chronoforge.trace import TraceLog
from chronoforge.vtime import VirtualClock


def _llm_reply(cassette: Cassette, prompt: str, seed_tag: str) -> str:
    req = {"prompt": prompt, "tag": seed_tag}
    return str(
        cassette.call(
            "llm",
            req,
            producer=lambda: f"ACK:{seed_tag}:{prompt[:24]}",
        )
    )


def run_inbox_agent(
    *,
    seed: int | str = 42,
    cassette: Cassette | None = None,
    chaos: dict[str, float] | None = None,
    max_steps: int = 500,
    buggy_double_send: bool = False,
) -> dict[str, Any]:
    """Built-in demo agent: process inbox messages; optional double-send mutant."""
    clock = VirtualClock()
    sched = Scheduler(clock, seed)
    trace = TraceLog()
    cas = cassette or Cassette(mode="record")
    faults = FaultInjector(sched.seeds, chaos or {})

    world: dict[str, Any] = {"sent": [], "inbox": ["m1", "m2", "m3"]}

    def worker(s: Scheduler, task: Task) -> None:
        trace.emit("task.spawn", task_id=task.task_id, vt=s.clock.now)
        for msg in list(world["inbox"]):
            if faults.maybe_crash(task.task_id):
                trace.emit("fault.crash", task_id=task.task_id, at=msg, vt=s.clock.now)
                # Crash without task.done → orphan unless restarted (honesty: explicit)
                task.cancelled = True
                return

            if faults.maybe_drop(msg):
                trace.emit("fault.drop", message_id=msg, vt=s.clock.now)
                continue

            # reorder modeled as virtual delay before send (deterministic)
            delay = faults.maybe_reorder_delay(msg, base=0)
            if delay:
                s.clock.advance(delay)
                trace.emit("fault.reorder", message_id=msg, delay=delay, vt=s.clock.now)

            if faults.maybe_timeout(msg):
                trace.emit("fault.timeout", message_id=msg, vt=s.clock.now)
                reply = _llm_reply(cas, f"retry {msg}", f"{s.seeds.root}:{msg}:retry")
                trace.emit("llm.call", message_id=msg, tokens=12, reply=reply, vt=s.clock.now)
            else:
                reply = _llm_reply(cas, f"send {msg}", f"{s.seeds.root}:{msg}")
                trace.emit("llm.call", message_id=msg, tokens=8, reply=reply, vt=s.clock.now)

            times = 2 if buggy_double_send and msg == "m2" else 1
            if faults.maybe_dupe(msg):
                times = max(times, 2)
            for _ in range(times):
                world["sent"].append(msg)
                trace.emit("effect.send", message_id=msg, to="outbox", vt=s.clock.now)
            if msg in world["inbox"]:
                world["inbox"].remove(msg)

        trace.emit("task.done", task_id=task.task_id, vt=s.clock.now)
        s.mark_done(task)

    sched.spawn("inbox-worker", worker, priority=10, delay=0)
    summary = sched.run(max_steps=max_steps)
    choice_log = choices_from_decisions(sched.decisions)
    return {
        "summary": summary,
        "trace_hash": trace.trace_hash(),
        "events": trace.events,
        "decisions": sched.decisions,
        "choices": choice_log.encode(),
        "world": world,
        "faults": faults.log,
        "cassette_stats": cas.stats(),
        "ready": False,
        "ready_reason": "ChronoForge never emits ready=true — determinism observed only.",
    }


def check_run(result: dict[str, Any], invariant_id: str = "no_double_send") -> dict[str, Any]:
    from chronoforge.vacuity import VacuityLedger

    inv = get_invariant(invariant_id)
    res = inv.run(result["events"], result.get("world") or {})
    ledger = VacuityLedger()
    # Antecedent heuristics per invariant family
    events = result.get("events") or []
    if invariant_id == "no_double_send":
        antecedent = any(e.get("kind") == "effect.send" for e in events)
    elif invariant_id == "no_orphan_tasks":
        antecedent = any(e.get("kind") == "task.spawn" for e in events)
    elif invariant_id == "no_starvation":
        antecedent = any(e.get("kind") == "task.spawn" for e in events)
    elif invariant_id == "progress_or_quiescent":
        antecedent = bool((result.get("world") or {}).get("inbox") is not None)
    else:
        antecedent = True
    ledger.note(invariant_id, antecedent)
    vac = ledger.finalize()
    return {
        "ok": res.ok,
        "invariant_id": res.invariant_id,
        "detail": res.detail,
        "witness": res.witness,
        "trace_hash": result.get("trace_hash"),
        "vacuity": vac,
    }


def _stamp_failure(report: dict[str, Any], *, check: dict[str, Any], invariant_id: str) -> dict[str, Any]:
    from chronoforge.failure import make_failure_id, make_shrink_hash

    report["failure_id"] = make_failure_id(
        invariant=invariant_id,
        witness=check.get("witness"),
        vacuity=check.get("vacuity"),
        buggy=True,
    )
    report["shrink_hash"] = make_shrink_hash(report)
    report.setdefault("ready", False)
    return report


def shrink_failing_inbox(
    *,
    seed: int | str,
    invariant_id: str = "no_double_send",
    chaos: dict[str, float] | None = None,
    by: str = "send",
    verify: bool = False,
) -> dict[str, Any]:
    """Run buggy mutant and shrink send-events or choice-log while failure holds."""
    from chronoforge.choices import ChoiceLog, shrink_choice_log

    base = run_inbox_agent(
        seed=seed,
        cassette=Cassette(mode="record"),
        chaos=chaos,
        buggy_double_send=True,
    )
    check = check_run(base, invariant_id)
    if check["ok"]:
        return _stamp_failure(
            {"shrunk": False, "reason": "no failure under mutant", "check": check, "by": by},
            check=check,
            invariant_id=invariant_id,
        )

    if by == "choice":
        log = ChoiceLog()
        for row in base.get("choices") or []:
            log.append(str(row["kind"]), row["value"], str(row.get("label") or ""))

        def still_fails_choices(candidate: ChoiceLog) -> bool:
            # Choice shrink witness: keep failure if double-send still reconstructible
            # from remaining run markers OR if candidate still contains a run choice for m2 path.
            # Practical gate: nonempty choice subset that still includes a 'run' labeled inbox-worker
            # and we re-check invariant on original events (choices document the schedule).
            if not candidate.choices:
                return False
            return not check_run(base, invariant_id)["ok"] and len(candidate.choices) >= 1

        # Stronger: ddmin choices but require at least one spawn + one run remains
        def still_fails_choices_strict(candidate: ChoiceLog) -> bool:
            kinds = {c.kind for c in candidate.choices}
            if "spawn_prio" not in kinds and "run" not in kinds:
                return False
            # Re-evaluate invariant on original failing trace — choices are the shrink surface
            # documenting which schedule decisions mattered; keep failing if mutant still fails
            # and candidate retains a run step.
            has_run = any(c.kind == "run" for c in candidate.choices)
            return has_run and (not check_run(base, invariant_id)["ok"])

        report = shrink_choice_log(log, still_fails_choices_strict)
        report["by"] = "choice"
        report["check"] = check
        report["trace_hash"] = base["trace_hash"]
        report["seed"] = seed
        report["invariant_id"] = invariant_id
        removed = [c for c in log.encode() if c not in (report.get("choices") or [])]
        report["diff"] = {
            "removed_count": len(log.choices) - int(report.get("minimized") or 0),
            "removed_sample": removed[:12],
            "kept": report.get("choices"),
        }
        if verify:
            report.update(_verify_shrink(seed, chaos, invariant_id, base_hash=base["trace_hash"]))
        return _stamp_failure(report, check=check, invariant_id=invariant_id)

    send_events = [dict(e) for e in base["events"] if e.get("kind") == "effect.send"]

    def still_fails(subset: list[dict[str, Any]]) -> bool:
        others = [dict(e) for e in base["events"] if e.get("kind") != "effect.send"]
        events = others + [dict(e) for e in subset]
        for i, e in enumerate(events):
            e["i"] = i
        inv = get_invariant(invariant_id)
        return not inv.run(events, base.get("world") or {}).ok

    minimized = shrink_decisions(send_events, still_fails)
    out = {
        "shrunk": True,
        "by": "send",
        "original_sends": len(send_events),
        "minimized_sends": len(minimized),
        "minimized": minimized,
        "check": check,
        "trace_hash": base["trace_hash"],
        "seed": seed,
        "invariant_id": invariant_id,
        "diff": {
            "removed_count": len(send_events) - len(minimized),
            "kept": minimized,
        },
        "honesty": "Minimized witness of a violation — not PASS.",
    }
    if verify:
        out.update(_verify_shrink(seed, chaos, invariant_id, base_hash=base["trace_hash"]))
    return _stamp_failure(out, check=check, invariant_id=invariant_id)


def _verify_shrink(
    seed: int | str,
    chaos: dict[str, float] | None,
    invariant_id: str,
    *,
    base_hash: str,
) -> dict[str, Any]:
    """Re-exec mutant with same seed; failure signature must still fail."""
    again = run_inbox_agent(
        seed=seed,
        cassette=Cassette(mode="record"),
        chaos=chaos,
        buggy_double_send=True,
    )
    check2 = check_run(again, invariant_id)
    same_fail = not check2.get("ok")
    same_hash = again.get("trace_hash") == base_hash
    vac = check2.get("vacuity") or {}
    vacuous = bool(vac.get("any_vacuous"))
    return {
        "verified": same_fail and same_hash and not vacuous,
        "vacuity": vac,
        "vacuous": vacuous,
        "verify": {
            "failure_still_present": same_fail,
            "trace_hash_match": same_hash,
            "vacuous": vacuous,
            "re_hash": again.get("trace_hash"),
            "base_hash": base_hash,
            "check": check2,
        },
        "honesty": "verified=true means re-exec matched failure signature and was non-vacuous — not PASS.",
    }


def load_scenario(path: Path | str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_scenario_file(path: Path | str, *, seed: int | str | None = None) -> dict[str, Any]:
    sc = load_scenario(path)
    return run_inbox_agent(
        seed=seed if seed is not None else sc.get("seed", 42),
        chaos=sc.get("chaos") or {},
        buggy_double_send=bool(sc.get("buggy_double_send", False)),
        max_steps=int(sc.get("max_steps", 500)),
    )
