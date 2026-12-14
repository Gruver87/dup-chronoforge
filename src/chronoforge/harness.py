"""Scenario harness — run / replay / shrink built-in agent stacks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chronoforge.cassette import Cassette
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
    return {
        "summary": summary,
        "trace_hash": trace.trace_hash(),
        "events": trace.events,
        "decisions": sched.decisions,
        "world": world,
        "faults": faults.log,
        "cassette_stats": cas.stats(),
        "ready": False,
        "ready_reason": "ChronoForge never emits ready=true — determinism observed only.",
    }


def check_run(result: dict[str, Any], invariant_id: str = "no_double_send") -> dict[str, Any]:
    inv = get_invariant(invariant_id)
    res = inv.run(result["events"], result.get("world") or {})
    return {
        "ok": res.ok,
        "invariant_id": res.invariant_id,
        "detail": res.detail,
        "witness": res.witness,
        "trace_hash": result.get("trace_hash"),
    }


def shrink_failing_inbox(
    *,
    seed: int | str,
    invariant_id: str = "no_double_send",
    chaos: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Run buggy mutant and shrink send-events while failure holds."""
    base = run_inbox_agent(
        seed=seed,
        cassette=Cassette(mode="record"),
        chaos=chaos,
        buggy_double_send=True,
    )
    check = check_run(base, invariant_id)
    if check["ok"]:
        return {"shrunk": False, "reason": "no failure under mutant", "check": check}

    send_events = [dict(e) for e in base["events"] if e.get("kind") == "effect.send"]

    def still_fails(subset: list[dict[str, Any]]) -> bool:
        others = [dict(e) for e in base["events"] if e.get("kind") != "effect.send"]
        events = others + [dict(e) for e in subset]
        for i, e in enumerate(events):
            e["i"] = i
        inv = get_invariant(invariant_id)
        return not inv.run(events, base.get("world") or {}).ok

    minimized = shrink_decisions(send_events, still_fails)
    return {
        "shrunk": True,
        "original_sends": len(send_events),
        "minimized_sends": len(minimized),
        "minimized": minimized,
        "check": check,
        "trace_hash": base["trace_hash"],
        "seed": seed,
        "invariant_id": invariant_id,
        "honesty": "Minimized witness of a violation — not PASS.",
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
